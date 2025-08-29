"""
State Management System for LangGraph Agent
Handles persistent state across all 11 workflow stages
"""

import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, asdict, field
from copy import deepcopy


@dataclass
class CustomerSupportState:
    """Main state object for customer support workflow"""
    
    # Core input fields
    customer_name: str = ""
    email: str = ""
    query: str = ""
    priority: str = "normal"
    ticket_id: str = ""
    
    # Optional input fields
    account_id: Optional[str] = None
    product_category: Optional[str] = None
    previous_tickets: List[Dict[str, Any]] = field(default_factory=list)
    
    # Workflow tracking
    current_stage: int = 1
    stage_history: List[Dict[str, Any]] = field(default_factory=list)
    workflow_status: str = "active"  # active, completed, failed, escalated
    
    # Stage-specific data
    parsed_data: Dict[str, Any] = field(default_factory=dict)
    entities: Dict[str, Any] = field(default_factory=dict)
    normalized_fields: Dict[str, Any] = field(default_factory=dict)
    enrichment_data: Dict[str, Any] = field(default_factory=dict)
    flags_and_calculations: Dict[str, Any] = field(default_factory=dict)
    clarification_data: Dict[str, Any] = field(default_factory=dict)
    human_responses: List[Dict[str, Any]] = field(default_factory=list)
    knowledge_base_results: List[Dict[str, Any]] = field(default_factory=list)
    decision_data: Dict[str, Any] = field(default_factory=dict)
    ticket_updates: List[Dict[str, Any]] = field(default_factory=list)
    generated_response: Dict[str, Any] = field(default_factory=dict)
    api_execution_results: List[Dict[str, Any]] = field(default_factory=list)
    notification_results: List[Dict[str, Any]] = field(default_factory=list)
    
    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Final output
    final_payload: Dict[str, Any] = field(default_factory=dict)


class StateManager:
    """Manages state persistence and transitions across workflow stages"""
    
    def __init__(self):
        self.current_state: Optional[CustomerSupportState] = None
        self.state_history: List[Dict[str, Any]] = []
        self.max_history = 100
        
        # Stage definitions for validation
        self.stage_names = {
            1: "INTAKE",
            2: "UNDERSTAND", 
            3: "PREPARE",
            4: "ASK",
            5: "WAIT",
            6: "RETRIEVE",
            7: "DECIDE",
            8: "UPDATE",
            9: "CREATE",
            10: "DO",
            11: "COMPLETE"
        }
    
    def initialize_state(self, input_data: Dict[str, Any]) -> CustomerSupportState:
        """Initialize new state from input data"""
        # Validate required fields
        required_fields = ["customer_name", "email", "query", "priority", "ticket_id"]
        missing_fields = [field for field in required_fields if field not in input_data or not input_data[field]]
        
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")
        
        # Create new state
        state = CustomerSupportState(
            customer_name=input_data["customer_name"],
            email=input_data["email"],
            query=input_data["query"],
            priority=input_data.get("priority", "normal"),
            ticket_id=input_data["ticket_id"],
            account_id=input_data.get("account_id"),
            product_category=input_data.get("product_category"),
            previous_tickets=input_data.get("previous_tickets", [])
        )
        
        # Add initial stage entry
        self._add_stage_entry(state, 1, "INTAKE", "initialized", {"input_data": input_data})
        
        self.current_state = state
        self._save_state_snapshot()
        
        return state
    
    def get_current_state(self) -> Optional[CustomerSupportState]:
        """Get current state"""
        return self.current_state
    
    def update_state(self, updates: Dict[str, Any]) -> CustomerSupportState:
        """Update current state with new data"""
        if not self.current_state:
            raise ValueError("No active state to update")
        
        # Update timestamp
        updates["updated_at"] = datetime.now().isoformat()
        
        # Apply updates
        for key, value in updates.items():
            if hasattr(self.current_state, key):
                setattr(self.current_state, key, value)
        
        self._save_state_snapshot()
        return self.current_state
    
    def transition_to_stage(self, stage_number: int, stage_data: Dict[str, Any] = None) -> bool:
        """Transition to a new workflow stage"""
        if not self.current_state:
            raise ValueError("No active state for stage transition")
        
        if stage_number not in self.stage_names:
            raise ValueError(f"Invalid stage number: {stage_number}")
        
        stage_name = self.stage_names[stage_number]
        
        # Validate stage progression (allow some flexibility for non-linear workflows)
        if stage_number < self.current_state.current_stage:
            # Going backwards - log as warning but allow
            print(f"Warning: Moving backwards from stage {self.current_state.current_stage} to {stage_number}")
        
        # Update current stage
        old_stage = self.current_state.current_stage
        self.current_state.current_stage = stage_number
        self.current_state.updated_at = datetime.now().isoformat()
        
        # Add stage entry
        self._add_stage_entry(
            self.current_state, 
            stage_number, 
            stage_name, 
            "entered",
            stage_data or {}
        )
        
        self._save_state_snapshot()
        
        return True
    
    def complete_stage(self, stage_number: int, stage_results: Dict[str, Any]) -> bool:
        """Mark a stage as completed with results"""
        if not self.current_state:
            raise ValueError("No active state")
        
        if stage_number != self.current_state.current_stage:
            print(f"Warning: Completing stage {stage_number} but current stage is {self.current_state.current_stage}")
        
        stage_name = self.stage_names.get(stage_number, f"STAGE_{stage_number}")
        
        # Store stage-specific results
        self._store_stage_results(stage_number, stage_results)
        
        # Add completion entry
        self._add_stage_entry(
            self.current_state,
            stage_number,
            stage_name,
            "completed",
            stage_results
        )
        
        self._save_state_snapshot()
        return True
    
    def _store_stage_results(self, stage_number: int, results: Dict[str, Any]):
        """Store results in appropriate state fields based on stage"""
        if not self.current_state:
            return
        
        # Map stage results to state fields
        stage_field_mapping = {
            2: "parsed_data",  # UNDERSTAND
            3: "normalized_fields",  # PREPARE  
            4: "clarification_data",  # ASK
            5: "human_responses",  # WAIT
            6: "knowledge_base_results",  # RETRIEVE
            7: "decision_data",  # DECIDE
            8: "ticket_updates",  # UPDATE
            9: "generated_response",  # CREATE
            10: "api_execution_results",  # DO
            11: "final_payload"  # COMPLETE
        }
        
        if stage_number in stage_field_mapping:
            field_name = stage_field_mapping[stage_number]
            
            if field_name in ["human_responses", "knowledge_base_results", "ticket_updates", "api_execution_results"]:
                # These are list fields - append results
                current_list = getattr(self.current_state, field_name)
                current_list.append({
                    "timestamp": datetime.now().isoformat(),
                    "stage": stage_number,
                    "data": results
                })
            else:
                # These are dict fields - update with results
                setattr(self.current_state, field_name, results)
        
        # Special handling for entity extraction
        if stage_number == 2 and "entities" in results:
            self.current_state.entities = results["entities"]
        
        # Special handling for enrichment data
        if stage_number == 3 and "enrichment_data" in results:
            self.current_state.enrichment_data = results["enrichment_data"]
        
        # Special handling for flags and calculations
        if stage_number == 3 and "flags_and_calculations" in results:
            self.current_state.flags_and_calculations = results["flags_and_calculations"]
    
    def _add_stage_entry(self, state: CustomerSupportState, stage_number: int, stage_name: str, action: str, data: Dict[str, Any]):
        """Add entry to stage history"""
        entry = {
            "stage_number": stage_number,
            "stage_name": stage_name,
            "action": action,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        state.stage_history.append(entry)
    
    def _save_state_snapshot(self):
        """Save current state snapshot to history"""
        if not self.current_state:
            return
        
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "state": asdict(self.current_state)
        }
        
        self.state_history.append(snapshot)
        
        # Trim history if too long
        if len(self.state_history) > self.max_history:
            self.state_history = self.state_history[-self.max_history:]
    
    def get_stage_history(self) -> List[Dict[str, Any]]:
        """Get stage transition history"""
        if not self.current_state:
            return []
        
        return self.current_state.stage_history.copy()
    
    def get_state_snapshot(self, timestamp: str = None) -> Optional[Dict[str, Any]]:
        """Get state snapshot at specific timestamp"""
        if timestamp:
            for snapshot in self.state_history:
                if snapshot["timestamp"] == timestamp:
                    return snapshot
            return None
        else:
            # Return latest snapshot
            return self.state_history[-1] if self.state_history else None
    
    def export_state(self) -> Dict[str, Any]:
        """Export current state as dictionary"""
        if not self.current_state:
            return {}
        
        return asdict(self.current_state)
    
    def import_state(self, state_data: Dict[str, Any]) -> CustomerSupportState:
        """Import state from dictionary"""
        # Convert dict back to state object
        state = CustomerSupportState(**state_data)
        self.current_state = state
        self._save_state_snapshot()
        return state
    
    def save_to_file(self, filepath: str):
        """Save current state to JSON file"""
        if not self.current_state:
            raise ValueError("No state to save")
        
        state_data = {
            "current_state": asdict(self.current_state),
            "state_history": self.state_history,
            "exported_at": datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(state_data, f, indent=2)
    
    def load_from_file(self, filepath: str) -> CustomerSupportState:
        """Load state from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # Restore current state
        self.current_state = CustomerSupportState(**data["current_state"])
        
        # Restore history
        self.state_history = data.get("state_history", [])
        
        return self.current_state
    
    def get_workflow_summary(self) -> Dict[str, Any]:
        """Get summary of workflow progress"""
        if not self.current_state:
            return {"status": "no_active_workflow"}
        
        completed_stages = []
        current_stage_name = self.stage_names.get(self.current_state.current_stage, "UNKNOWN")
        
        # Count completed stages
        for entry in self.current_state.stage_history:
            if entry["action"] == "completed":
                completed_stages.append(entry["stage_number"])
        
        progress_percentage = (len(set(completed_stages)) / 11) * 100
        
        return {
            "session_id": self.current_state.session_id,
            "ticket_id": self.current_state.ticket_id,
            "customer_name": self.current_state.customer_name,
            "current_stage": self.current_state.current_stage,
            "current_stage_name": current_stage_name,
            "completed_stages": sorted(set(completed_stages)),
            "progress_percentage": progress_percentage,
            "workflow_status": self.current_state.workflow_status,
            "created_at": self.current_state.created_at,
            "updated_at": self.current_state.updated_at,
            "total_stage_transitions": len(self.current_state.stage_history)
        }
    
    def reset_state(self):
        """Reset state manager"""
        self.current_state = None
        self.state_history = []
