"""
LangGraph Customer Support Agent
Main orchestration engine that coordinates the 11-stage workflow
"""

import asyncio
import yaml
import json
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from pathlib import Path

from ..utils.simple_langgraph import StateGraph, END, MemorySaver

from .state_manager import StateManager, CustomerSupportState
from .stage_definitions import get_stage, get_all_stages, STAGE_REGISTRY
from ..mcp.mcp_client import MCPConnectionManager
from ..utils.logging_utils import StructuredLogger


class LangGraphCustomerSupportAgent:
    """
    Langie - A structured and logical Lang Graph Agent for customer support workflows
    
    Personality:
    - Thinks in stages: each node represents a clear phase of the workflow
    - Carefully carries forward state variables from one stage to the next
    - Always knows whether to execute sequentially (deterministic) or choose dynamically (non-deterministic)
    - Orchestrates MCP clients to call either Atlas or Common servers as needed
    - Logs every decision clearly and outputs a final structured payload
    """
    
    def __init__(self, config_path: str = "config/agent_config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        
        # Initialize components
        self.state_manager = StateManager()
        self.mcp_manager = MCPConnectionManager()
        self.logger = StructuredLogger("LangieAgent")
        
        # LangGraph components
        self.graph = None
        self.checkpointer = MemorySaver()
        
        # Agent metadata
        self.agent_name = self.config["agent"]["name"]
        self.agent_version = self.config["agent"]["version"]
        self.agent_description = self.config["agent"]["description"]
        
        print(f"🤖 Initializing {self.agent_name} v{self.agent_version}")
        print(f"📝 {self.agent_description}")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load agent configuration from YAML file"""
        config_file = Path(self.config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    
    async def initialize(self) -> bool:
        """Initialize the agent and all its components"""
        try:
            print("🔧 Initializing MCP connections...")
            mcp_initialized = await self.mcp_manager.initialize()
            
            if not mcp_initialized:
                print("❌ Failed to initialize MCP connections")
                return False
            
            print("✅ MCP connections established")
            
            # Build the LangGraph workflow
            print("🏗️  Building LangGraph workflow...")
            self._build_workflow_graph()
            
            print("✅ LangGraph workflow ready")
            print(f"📊 Configured {len(self.config['stages'])} workflow stages")
            
            return True
            
        except Exception as e:
            print(f"❌ Initialization failed: {e}")
            return False
    
    def _build_workflow_graph(self):
        """Build the LangGraph state graph with all 11 stages"""
        
        try:
            # Create the state graph
            workflow = StateGraph(CustomerSupportState)
            
            # Add all stage nodes
            for stage_key, stage_config in self.config["stages"].items():
                try:
                    # Convert stage key to integer
                    if isinstance(stage_key, str):
                        stage_num = int(stage_key)
                    else:
                        stage_num = stage_key
                    
                    stage_name = stage_config["name"]
                    
                    print(f"   Adding stage {stage_num}: {stage_name}")
                    
                    # Create stage execution function
                    stage_func = self._create_stage_function(stage_num)
                    
                    # Add node to graph
                    workflow.add_node(stage_name, stage_func)
                    
                except Exception as e:
                    print(f"   ❌ Error adding stage {stage_key}: {e}")
                    print(f"   Stage key type: {type(stage_key)}")
                    print(f"   Stage config: {stage_config}")
                    raise
            
            # Define the workflow edges (stage transitions)
            self._add_workflow_edges(workflow)
            
            # Set entry point
            workflow.set_entry_point("INTAKE")
            
            # Compile the graph
            self.graph = workflow.compile(checkpointer=self.checkpointer)
            
            print("🔗 Workflow graph compiled with stage transitions:")
            for i in range(1, 12):
                stage_key = str(i)
                if stage_key in self.config["stages"]:
                    stage_config = self.config["stages"][stage_key]
                    mode_icon = self._get_mode_icon(stage_config["mode"])
                    print(f"   {stage_config['emoji']} {i}. {stage_config['name']} {mode_icon}")
                else:
                    print(f"   ❌ Stage {i} not found in config")
                
        except Exception as e:
            print(f"❌ Error building workflow graph: {e}")
            print(f"   Config stages keys: {list(self.config['stages'].keys())}")
            raise
    
    def _create_stage_function(self, stage_number: int) -> Callable:
        """Create a stage execution function for LangGraph"""
        
        async def stage_function(state: CustomerSupportState) -> CustomerSupportState:
            """Execute a specific workflow stage"""
            
            # Get stage instance
            stage = get_stage(stage_number)
            
            # Log stage transition
            self.logger.log_stage_transition(
                stage_number, 
                stage.stage_name, 
                state.ticket_id,
                state.customer_name
            )
            
            # Transition to this stage
            self.state_manager.current_state = state
            self.state_manager.transition_to_stage(stage_number)
            
            try:
                # Execute stage logic
                stage_result = await stage.execute(state, self.mcp_manager)
                
                if stage_result.get("success", False):
                    # Complete stage with results
                    self.state_manager.complete_stage(stage_number, stage_result)
                    
                    # Update state with stage results
                    self._update_state_from_stage_result(state, stage_number, stage_result)
                    
                    self.logger.log_stage_completion(
                        stage_number,
                        stage.stage_name,
                        True,
                        stage_result
                    )
                    
                else:
                    # Stage failed
                    error_msg = stage_result.get("error", "Unknown error")
                    self.logger.log_stage_completion(
                        stage_number,
                        stage.stage_name,
                        False,
                        {"error": error_msg}
                    )
                    
                    # Update workflow status
                    state.workflow_status = "failed"
                
            except Exception as e:
                error_msg = f"Stage {stage_number} execution failed: {str(e)}"
                self.logger.log_error(error_msg, {"stage": stage_number, "exception": str(e)})
                
                # Update workflow status
                state.workflow_status = "failed"
            
            return state
        
        return stage_function
    
    def _add_workflow_edges(self, workflow: StateGraph):
        """Add edges between workflow stages"""
        
        # Sequential flow for most stages
        stage_transitions = [
            ("INTAKE", "UNDERSTAND"),
            ("UNDERSTAND", "PREPARE"),
            ("PREPARE", "ASK"),
            ("ASK", self._ask_conditional),  # Conditional based on clarification needed
            ("WAIT", "RETRIEVE"),
            ("RETRIEVE", "DECIDE"),
            ("DECIDE", self._decide_conditional),  # Conditional based on escalation
            ("UPDATE", "CREATE"),
            ("CREATE", "DO"),
            ("DO", "COMPLETE"),
            ("COMPLETE", END)
        ]
        
        # Add edges
        for source, target in stage_transitions:
            if callable(target):
                # Conditional edge
                workflow.add_conditional_edges(source, target)
            else:
                # Direct edge
                workflow.add_edge(source, target)
    
    def _ask_conditional(self, state: CustomerSupportState) -> str:
        """Conditional logic for ASK stage"""
        # Check if clarification is needed
        if hasattr(state, 'clarification_data') and state.clarification_data.get("clarification_needed", False):
            return "WAIT"  # Go to WAIT stage for human response
        else:
            return "RETRIEVE"  # Skip to RETRIEVE if no clarification needed
    
    def _decide_conditional(self, state: CustomerSupportState) -> str:
        """Conditional logic for DECIDE stage (non-deterministic)"""
        # This is where the non-deterministic behavior happens
        escalated = state.decision_data.get("escalate", False)
        
        if escalated:
            # If escalated, we still update the ticket but mark it as escalated
            return "UPDATE"
        else:
            # Normal flow continues to UPDATE
            return "UPDATE"
    
    def _update_state_from_stage_result(self, state: CustomerSupportState, stage_number: int, result: Dict[str, Any]):
        """Update state object with stage execution results"""
        
        # Stage-specific state updates
        if stage_number == 2:  # UNDERSTAND
            if "parsed_data" in result:
                state.parsed_data = result["parsed_data"]
            if "entities" in result:
                state.entities = result["entities"]
        
        elif stage_number == 3:  # PREPARE
            if "normalized_fields" in result:
                state.normalized_fields = result["normalized_fields"]
            if "enrichment_data" in result:
                state.enrichment_data = result["enrichment_data"]
            if "flags_and_calculations" in result:
                state.flags_and_calculations = result["flags_and_calculations"]
        
        elif stage_number == 4:  # ASK
            state.clarification_data = result
        
        elif stage_number == 5:  # WAIT
            if "response_record" in result:
                state.human_responses.append({
                    "timestamp": datetime.now().isoformat(),
                    "stage": stage_number,
                    "data": result
                })
        
        elif stage_number == 6:  # RETRIEVE
            if "retrieved_data" in result:
                state.knowledge_base_results.append({
                    "timestamp": datetime.now().isoformat(),
                    "stage": stage_number,
                    "data": result
                })
        
        elif stage_number == 7:  # DECIDE
            if "decision_data" in result:
                state.decision_data = result["decision_data"]
        
        elif stage_number == 8:  # UPDATE
            if "update_results" in result:
                state.ticket_updates.append({
                    "timestamp": datetime.now().isoformat(),
                    "stage": stage_number,
                    "data": result
                })
        
        elif stage_number == 9:  # CREATE
            if "generated_response" in result:
                state.generated_response = result["generated_response"]
        
        elif stage_number == 10:  # DO
            if "execution_results" in result:
                state.api_execution_results.append({
                    "timestamp": datetime.now().isoformat(),
                    "stage": stage_number,
                    "data": result
                })
                
                # Also store notification results
                if "execution_results" in result["execution_results"]:
                    notification_data = result["execution_results"].get("notification", {})
                    if notification_data:
                        state.notification_results.append({
                            "timestamp": datetime.now().isoformat(),
                            "stage": stage_number,
                            "data": notification_data
                        })
        
        elif stage_number == 11:  # COMPLETE
            if "final_payload" in result:
                state.final_payload = result["final_payload"]
                state.workflow_status = "completed"
        
        # Update timestamp
        state.updated_at = datetime.now().isoformat()
    
    def _get_mode_icon(self, mode: str) -> str:
        """Get icon for stage mode"""
        mode_icons = {
            "entry_point": "🚪",
            "deterministic": "⚡",
            "non_deterministic": "🎲",
            "human_interaction": "👤",
            "output_point": "🏁"
        }
        return mode_icons.get(mode, "❓")
    
    async def process_customer_request(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a customer support request through the complete 11-stage workflow
        
        Args:
            input_data: Customer request payload with required fields:
                - customer_name: str
                - email: str  
                - query: str
                - priority: str
                - ticket_id: str
        
        Returns:
            Final structured payload with workflow results
        """
        
        print(f"\n🎫 Processing customer request: {input_data.get('ticket_id', 'Unknown')}")
        print(f"👤 Customer: {input_data.get('customer_name', 'Unknown')}")
        print("=" * 60)
        
        try:
            # Initialize state from input
            state = self.state_manager.initialize_state(input_data)
            
            # Create thread configuration for LangGraph
            thread_config = {
                "configurable": {
                    "thread_id": state.session_id
                }
            }
            
            # Execute the workflow
            print("🚀 Starting workflow execution...")
            
            final_state = None
            async for step in self.graph.astream(state, thread_config):
                # Process each step in the workflow
                for node_name, node_state in step.items():
                    if node_name != "__end__":
                        print(f"📍 Completed: {node_name}")
                        final_state = node_state
            
            if final_state is None:
                raise Exception("Workflow execution failed - no final state")
            
            # Get final results
            final_payload = final_state.final_payload
            
            if not final_payload:
                raise Exception("No final payload generated")
            
            print("\n🎉 Workflow completed successfully!")
            print("=" * 60)
            
            # Log completion
            self.logger.log_workflow_completion(
                final_state.ticket_id,
                final_state.customer_name,
                final_payload["workflow_metadata"]["processing_time"],
                final_payload["resolution_details"]["escalated"]
            )
            
            return final_payload
            
        except Exception as e:
            error_msg = f"Workflow execution failed: {str(e)}"
            print(f"❌ {error_msg}")
            
            self.logger.log_error(error_msg, {
                "ticket_id": input_data.get("ticket_id", "unknown"),
                "customer_name": input_data.get("customer_name", "unknown"),
                "exception": str(e)
            })
            
            # Return error payload
            return {
                "workflow_metadata": {
                    "session_id": getattr(self.state_manager.current_state, 'session_id', 'unknown'),
                    "ticket_id": input_data.get("ticket_id", "unknown"),
                    "workflow_status": "failed",
                    "error": error_msg,
                    "failed_at": datetime.now().isoformat(),
                    "agent_version": self.agent_version
                },
                "customer_information": {
                    "customer_name": input_data.get("customer_name", "unknown"),
                    "email": input_data.get("email", "unknown")
                },
                "error_details": {
                    "error_message": error_msg,
                    "error_type": type(e).__name__
                }
            }
    
    async def get_workflow_status(self, session_id: str) -> Dict[str, Any]:
        """Get current workflow status for a session"""
        if self.state_manager.current_state and self.state_manager.current_state.session_id == session_id:
            return self.state_manager.get_workflow_summary()
        else:
            return {"status": "session_not_found", "session_id": session_id}
    
    def get_stage_definitions(self) -> List[Dict[str, Any]]:
        """Get all stage definitions with their configurations"""
        stages = []
        
        for stage_num, stage_config in self.config["stages"].items():
            stage_num = int(stage_num)
            stage = get_stage(stage_num)
            
            stages.append({
                "stage_number": stage_num,
                "stage_name": stage.stage_name,
                "emoji": stage.emoji,
                "mode": stage.mode,
                "description": stage_config.get("description", ""),
                "abilities": stage_config.get("abilities", []),
                "mcp_routing": stage_config.get("mcp_routing", {})
            })
        
        return stages
    
    def get_agent_info(self) -> Dict[str, Any]:
        """Get agent information and capabilities"""
        return {
            "agent_name": self.agent_name,
            "agent_version": self.agent_version,
            "description": self.agent_description,
            "total_stages": len(self.config["stages"]),
            "mcp_servers": list(self.config["mcp_servers"].keys()),
            "capabilities": [
                "Graph-based workflow orchestration",
                "State persistence across stages", 
                "MCP client integration",
                "Deterministic and non-deterministic execution",
                "Human interaction handling",
                "Automated decision making",
                "Structured logging and monitoring"
            ]
        }
    
    async def shutdown(self):
        """Shutdown the agent and cleanup resources"""
        print("🔄 Shutting down Langie agent...")
        
        try:
            await self.mcp_manager.shutdown()
            print("✅ MCP connections closed")
            
            # Save any pending state
            if self.state_manager.current_state:
                print("💾 Saving final state...")
                # Could save to file here if needed
            
            print("👋 Langie agent shutdown complete")
            
        except Exception as e:
            print(f"⚠️  Shutdown warning: {e}")


# Convenience function for creating and initializing the agent
async def create_langie_agent(config_path: str = "config/agent_config.yaml") -> LangGraphCustomerSupportAgent:
    """Create and initialize a Langie agent"""
    agent = LangGraphCustomerSupportAgent(config_path)
    
    initialized = await agent.initialize()
    if not initialized:
        raise Exception("Failed to initialize Langie agent")
    
    return agent
