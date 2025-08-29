"""
Stage Definitions for Customer Support Workflow
Implements all 11 stages with their specific logic and abilities
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

from ..mcp.mcp_client import MCPConnectionManager
from .state_manager import StateManager, CustomerSupportState


class WorkflowStage:
    """Base class for workflow stages"""
    
    def __init__(self, stage_number: int, stage_name: str, emoji: str, mode: str):
        self.stage_number = stage_number
        self.stage_name = stage_name
        self.emoji = emoji
        self.mode = mode  # deterministic, non_deterministic, human_interaction, entry_point, output_point
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        """Execute stage logic - to be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement execute method")
    
    def log_stage_start(self, state: CustomerSupportState):
        """Log stage start"""
        print(f"\n{self.emoji} Stage {self.stage_number}: {self.stage_name}")
        print(f"Mode: {self.mode}")
        print(f"Ticket: {state.ticket_id} | Customer: {state.customer_name}")
        print("-" * 50)


class IntakeStage(WorkflowStage):
    """Stage 1: INTAKE - Accept incoming request payload"""
    
    def __init__(self):
        super().__init__(1, "INTAKE", "📥", "entry_point")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        # Validate input payload
        required_fields = ["customer_name", "email", "query", "priority", "ticket_id"]
        missing_fields = []
        
        for field in required_fields:
            if not getattr(state, field, None):
                missing_fields.append(field)
        
        if missing_fields:
            return {
                "success": False,
                "error": f"Missing required fields: {missing_fields}",
                "missing_fields": missing_fields
            }
        
        # Log payload acceptance
        payload_info = {
            "customer_name": state.customer_name,
            "email": state.email,
            "query": state.query[:100] + "..." if len(state.query) > 100 else state.query,
            "priority": state.priority,
            "ticket_id": state.ticket_id,
            "timestamp": datetime.now().isoformat()
        }
        
        print(f"✅ Payload accepted for {state.customer_name}")
        print(f"   Email: {state.email}")
        print(f"   Priority: {state.priority}")
        print(f"   Query: {state.query[:100]}{'...' if len(state.query) > 100 else ''}")
        
        return {
            "success": True,
            "payload_accepted": True,
            "payload_info": payload_info
        }


class UnderstandStage(WorkflowStage):
    """Stage 2: UNDERSTAND - Parse request text and extract entities"""
    
    def __init__(self):
        super().__init__(2, "UNDERSTAND", "🧠", "deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        results = {}
        
        # Step 1: Parse request text (COMMON server)
        print("🔍 Parsing request text...")
        parse_result = await mcp_manager.execute_ability(
            "parse_request_text",
            raw_text=state.query,
            context={"customer_name": state.customer_name, "priority": state.priority}
        )
        
        if parse_result.get("error"):
            return {"success": False, "error": f"Parse failed: {parse_result['error']}"}
        
        structured_data = parse_result.get("structured_data", {})
        results["parsed_data"] = structured_data
        
        print(f"   ✅ Request type: {structured_data.get('request_type', 'unknown')}")
        print(f"   ✅ Category: {structured_data.get('category', 'unknown')}")
        print(f"   ✅ Urgency: {structured_data.get('urgency', 'normal')}")
        print(f"   ✅ Sentiment: {structured_data.get('sentiment', 'neutral')}")
        
        # Step 2: Extract entities (ATLAS server)
        print("🏷️  Extracting entities...")
        entity_result = await mcp_manager.execute_ability(
            "extract_entities",
            text=state.query,
            entity_types=["product", "account", "dates"]
        )
        
        if entity_result.get("error"):
            print(f"   ⚠️  Entity extraction failed: {entity_result['error']}")
            results["entities"] = {}
        else:
            entities = entity_result.get("entities", {})
            results["entities"] = entities
            
            for entity_type, entity_value in entities.items():
                print(f"   ✅ {entity_type}: {entity_value}")
        
        return {
            "success": True,
            "parsed_data": results["parsed_data"],
            "entities": results["entities"],
            "confidence": parse_result.get("confidence", 0.0)
        }


class PrepareStage(WorkflowStage):
    """Stage 3: PREPARE - Normalize fields, enrich records, add calculations"""
    
    def __init__(self):
        super().__init__(3, "PREPARE", "🛠️", "deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        results = {}
        
        # Step 1: Normalize fields (COMMON server)
        print("🔧 Normalizing fields...")
        raw_fields = {
            "customer_name": state.customer_name,
            "email": state.email,
            "ticket_id": state.ticket_id,
            "priority": state.priority,
            "created_at": state.created_at
        }
        
        normalize_result = await mcp_manager.execute_ability(
            "normalize_fields",
            raw_fields=raw_fields
        )
        
        if normalize_result.get("error"):
            return {"success": False, "error": f"Normalization failed: {normalize_result['error']}"}
        
        normalized_fields = normalize_result.get("normalized_fields", {})
        results["normalized_fields"] = normalized_fields
        print("   ✅ Fields normalized")
        
        # Step 2: Enrich records (ATLAS server)
        print("📊 Enriching customer records...")
        enrich_result = await mcp_manager.execute_ability(
            "enrich_records",
            customer_id=state.email,  # Using email as customer identifier
            ticket_id=state.ticket_id
        )
        
        if enrich_result.get("error"):
            print(f"   ⚠️  Enrichment failed: {enrich_result['error']}")
            enrichment_data = {}
        else:
            enrichment_data = {
                "sla_info": enrich_result.get("sla_info", {}),
                "historical_tickets": enrich_result.get("historical_tickets", []),
                "customer_tier": enrich_result.get("customer_tier", "standard")
            }
            
            sla_info = enrichment_data["sla_info"]
            print(f"   ✅ Customer tier: {enrichment_data['customer_tier']}")
            print(f"   ✅ SLA hours: {sla_info.get('sla_hours', 'unknown')}")
            print(f"   ✅ Historical tickets: {len(enrichment_data['historical_tickets'])}")
        
        results["enrichment_data"] = enrichment_data
        
        # Step 3: Add flags and calculations (COMMON server)
        print("🧮 Computing flags and calculations...")
        ticket_data = {
            **state.parsed_data,
            "created_at": state.created_at,
            "priority": state.priority
        }
        
        calc_result = await mcp_manager.execute_ability(
            "add_flags_calculations",
            ticket_data=ticket_data,
            sla_info=enrichment_data.get("sla_info", {})
        )
        
        if calc_result.get("error"):
            print(f"   ⚠️  Calculations failed: {calc_result['error']}")
            flags_calculations = {}
        else:
            flags_calculations = {
                "priority_score": calc_result.get("priority_score", 1),
                "sla_risk": calc_result.get("sla_risk", "low"),
                "flags": calc_result.get("flags", [])
            }
            
            print(f"   ✅ Priority score: {flags_calculations['priority_score']}")
            print(f"   ✅ SLA risk: {flags_calculations['sla_risk']}")
            print(f"   ✅ Flags: {', '.join(flags_calculations['flags']) if flags_calculations['flags'] else 'none'}")
        
        results["flags_and_calculations"] = flags_calculations
        
        return {
            "success": True,
            "normalized_fields": normalized_fields,
            "enrichment_data": enrichment_data,
            "flags_and_calculations": flags_calculations
        }


class AskStage(WorkflowStage):
    """Stage 4: ASK - Request missing information from human"""
    
    def __init__(self):
        super().__init__(4, "ASK", "❓", "human_interaction")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        # Determine what information might be missing
        missing_fields = []
        
        if not state.account_id:
            missing_fields.append("account_id")
        
        if not state.product_category:
            missing_fields.append("product_category")
        
        # Check if we need more details based on the query
        if len(state.query.split()) < 5:
            missing_fields.append("error_details")
        
        if not missing_fields:
            print("   ✅ No additional information needed")
            return {
                "success": True,
                "clarification_needed": False,
                "message": "No additional information required"
            }
        
        # Generate clarification questions (ATLAS server)
        print(f"❓ Generating clarification questions for: {', '.join(missing_fields)}")
        
        clarify_result = await mcp_manager.execute_ability(
            "clarify_question",
            missing_fields=missing_fields,
            context={
                "customer_name": state.customer_name,
                "query": state.query,
                "category": state.parsed_data.get("category", "general")
            }
        )
        
        if clarify_result.get("error"):
            return {"success": False, "error": f"Clarification generation failed: {clarify_result['error']}"}
        
        questions = clarify_result.get("clarification_questions", [])
        
        print("   📝 Questions generated:")
        for i, question in enumerate(questions, 1):
            print(f"      {i}. {question.get('question', 'Unknown question')}")
        
        return {
            "success": True,
            "clarification_needed": True,
            "questions": questions,
            "missing_fields": missing_fields,
            "question_type": clarify_result.get("question_type", "information_gathering")
        }


class WaitStage(WorkflowStage):
    """Stage 5: WAIT - Capture and store human response"""
    
    def __init__(self):
        super().__init__(5, "WAIT", "⏳", "deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        # Get human response (in demo, we'll simulate this)
        human_response = kwargs.get("human_response", "")
        
        if not human_response:
            # Simulate human response for demo
            if state.clarification_data.get("missing_fields"):
                missing_fields = state.clarification_data["missing_fields"]
                if "account_id" in missing_fields:
                    human_response = "My account ID is ACCT_12345"
                elif "product_category" in missing_fields:
                    human_response = "This is about billing issues"
                else:
                    human_response = "I tried restarting the application but the error persists"
            else:
                human_response = "Thank you for your help"
        
        print(f"💬 Human response received: {human_response}")
        
        # Extract structured answer (ATLAS server)
        print("🔍 Extracting structured data from response...")
        
        # Determine expected format based on missing fields
        expected_format = "general"
        if state.clarification_data.get("missing_fields"):
            missing_fields = state.clarification_data["missing_fields"]
            if "account_id" in missing_fields:
                expected_format = "account_id"
            elif "product_category" in missing_fields:
                expected_format = "product_category"
        
        extract_result = await mcp_manager.execute_ability(
            "extract_answer",
            raw_response=human_response,
            expected_format=expected_format
        )
        
        if extract_result.get("error"):
            print(f"   ⚠️  Extraction failed: {extract_result['error']}")
            extracted_data = {"response": human_response}
            validation_status = False
        else:
            extracted_data = extract_result.get("extracted_data", {})
            validation_status = extract_result.get("validation_status", False)
        
        print(f"   ✅ Data extracted: {extracted_data}")
        print(f"   ✅ Validation status: {validation_status}")
        
        # Store the response
        response_record = {
            "raw_response": human_response,
            "extracted_data": extracted_data,
            "validation_status": validation_status,
            "timestamp": datetime.now().isoformat()
        }
        
        return {
            "success": True,
            "response_captured": True,
            "response_record": response_record,
            "extracted_data": extracted_data,
            "validation_status": validation_status
        }


class RetrieveStage(WorkflowStage):
    """Stage 6: RETRIEVE - Search knowledge base and store data"""
    
    def __init__(self):
        super().__init__(6, "RETRIEVE", "📚", "deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        # Prepare search query
        search_query = state.query
        categories = []
        
        if state.parsed_data.get("category"):
            categories.append(state.parsed_data["category"])
        
        print(f"🔍 Searching knowledge base for: '{search_query[:50]}{'...' if len(search_query) > 50 else ''}'")
        if categories:
            print(f"   Categories: {', '.join(categories)}")
        
        # Search knowledge base (ATLAS server)
        search_result = await mcp_manager.execute_ability(
            "knowledge_base_search",
            query=search_query,
            categories=categories
        )
        
        if search_result.get("error"):
            return {"success": False, "error": f"Knowledge base search failed: {search_result['error']}"}
        
        search_results = search_result.get("search_results", [])
        relevance_scores = search_result.get("relevance_scores", [])
        
        print(f"   ✅ Found {len(search_results)} relevant articles")
        
        # Display top results
        for i, (result, score) in enumerate(zip(search_results[:3], relevance_scores[:3])):
            print(f"      {i+1}. {result.get('title', 'Untitled')} (relevance: {score})")
            print(f"         Solution score: {result.get('solution_score', 'N/A')}")
        
        # Store retrieved data
        retrieved_data = {
            "search_query": search_query,
            "categories": categories,
            "results": search_results,
            "relevance_scores": relevance_scores,
            "total_results": len(search_results),
            "timestamp": datetime.now().isoformat()
        }
        
        return {
            "success": True,
            "data_retrieved": True,
            "retrieved_data": retrieved_data,
            "results_count": len(search_results)
        }


class DecideStage(WorkflowStage):
    """Stage 7: DECIDE - Evaluate solutions and make escalation decisions (Non-deterministic)"""
    
    def __init__(self):
        super().__init__(7, "DECIDE", "⚖️", "non_deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        # Prepare solutions from knowledge base results
        solutions = []
        
        if state.knowledge_base_results:
            latest_kb_results = state.knowledge_base_results[-1]["data"]["retrieved_data"]
            for result in latest_kb_results.get("results", []):
                solutions.append({
                    "type": "knowledge_base",
                    "title": result.get("title", ""),
                    "content": result.get("content", ""),
                    "category": result.get("category", "general"),
                    "solution_score": result.get("solution_score", 60),
                    "complexity": "low" if result.get("solution_score", 60) > 85 else "medium"
                })
        
        # Add escalation as a potential solution
        solutions.append({
            "type": "escalation",
            "title": "Escalate to Human Agent",
            "content": "Transfer to specialized human agent for complex resolution",
            "category": "escalation",
            "solution_score": 70,
            "complexity": "high"
        })
        
        if not solutions:
            # Add generic solution if no KB results
            solutions.append({
                "type": "general",
                "title": "General Support Response",
                "content": "Provide general support guidance",
                "category": "general",
                "solution_score": 60,
                "complexity": "medium"
            })
        
        print(f"🤔 Evaluating {len(solutions)} potential solutions...")
        
        # Evaluate solutions (COMMON server)
        context = {
            "customer_tier": state.enrichment_data.get("customer_tier", "standard"),
            "priority_score": state.flags_and_calculations.get("priority_score", 1),
            "category": state.parsed_data.get("category", "general")
        }
        
        eval_result = await mcp_manager.execute_ability(
            "solution_evaluation",
            solutions=solutions,
            context=context
        )
        
        if eval_result.get("error"):
            return {"success": False, "error": f"Solution evaluation failed: {eval_result['error']}"}
        
        scored_solutions = eval_result.get("scored_solutions", [])
        best_solution = eval_result.get("best_solution", {})
        confidence_score = eval_result.get("confidence_score", 0)
        
        print(f"   ✅ Best solution: {best_solution.get('title', 'Unknown')} (score: {confidence_score})")
        
        # Make escalation decision (ATLAS server)
        print("🎯 Making escalation decision...")
        
        # Pass legal compliance information if present
        escalation_params = {
            "solution_score": confidence_score,
            "complexity": best_solution.get("complexity", "medium"),
            "customer_tier": context["customer_tier"]
        }
        
        # Check if this is a legal compliance issue
        if state.parsed_data.get("escalation_reason") == "legal_compliance":
            escalation_params["escalation_reason"] = "legal_compliance"
            escalation_params["category"] = "legal"
        
        escalation_result = await mcp_manager.execute_ability(
            "escalation_decision",
            **escalation_params
        )
        
        if escalation_result.get("error"):
            print(f"   ⚠️  Escalation decision failed: {escalation_result['error']}")
            escalation_decision = {"escalate": False, "escalation_reason": "Decision failed"}
        else:
            escalation_decision = {
                "escalate": escalation_result.get("escalate", False),
                "escalation_reason": escalation_result.get("escalation_reason", ""),
                "assigned_agent": escalation_result.get("assigned_agent", None)
            }
        
        if escalation_decision["escalate"]:
            print(f"   🚨 ESCALATION REQUIRED: {escalation_decision['escalation_reason']}")
            if escalation_decision["assigned_agent"]:
                print(f"   👤 Assigned to: {escalation_decision['assigned_agent']}")
        else:
            print("   ✅ No escalation needed - proceeding with automated resolution")
        
        decision_data = {
            "solutions_evaluated": len(scored_solutions),
            "best_solution": best_solution,
            "confidence_score": confidence_score,
            "escalation_decision": escalation_decision,
            "all_solutions": scored_solutions,
            "decision_timestamp": datetime.now().isoformat()
        }
        
        return {
            "success": True,
            "decision_made": True,
            "decision_data": decision_data,
            "escalate": escalation_decision["escalate"],
            "confidence_score": confidence_score
        }


class UpdateStage(WorkflowStage):
    """Stage 8: UPDATE - Update and close tickets"""
    
    def __init__(self):
        super().__init__(8, "UPDATE", "🔄", "deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        results = {}
        
        # Prepare ticket updates
        updates = {
            "status": "in_progress",
            "priority": state.flags_and_calculations.get("priority_score", 1),
            "category": state.parsed_data.get("category", "general"),
            "last_updated": datetime.now().isoformat()
        }
        
        # Add escalation info if escalated
        if state.decision_data.get("escalate", False):
            updates["status"] = "escalated"
            updates["assigned_agent"] = state.decision_data.get("escalation_decision", {}).get("assigned_agent")
        
        print(f"📝 Updating ticket {state.ticket_id}...")
        
        # Update ticket (ATLAS server)
        update_result = await mcp_manager.execute_ability(
            "update_ticket",
            ticket_id=state.ticket_id,
            updates=updates
        )
        
        if update_result.get("error"):
            print(f"   ⚠️  Ticket update failed: {update_result['error']}")
            results["update_status"] = False
        else:
            results["update_status"] = update_result.get("update_status", False)
            results["updated_fields"] = update_result.get("updated_fields", {})
            print("   ✅ Ticket updated successfully")
        
        # Close ticket if resolution is complete and not escalated
        should_close = (
            not state.decision_data.get("escalate", False) and
            state.decision_data.get("confidence_score", 0) > 85
        )
        
        if should_close:
            print(f"🔒 Closing ticket {state.ticket_id}...")
            
            resolution = {
                "resolution_type": "automated",
                "solution": state.decision_data.get("best_solution", {}),
                "confidence_score": state.decision_data.get("confidence_score", 0),
                "resolved_by": "Langie_Agent"
            }
            
            close_result = await mcp_manager.execute_ability(
                "close_ticket",
                ticket_id=state.ticket_id,
                resolution=resolution
            )
            
            if close_result.get("error"):
                print(f"   ⚠️  Ticket closure failed: {close_result['error']}")
                results["closure_status"] = False
            else:
                results["closure_status"] = close_result.get("closure_status", False)
                results["closure_timestamp"] = close_result.get("closure_timestamp", "")
                print("   ✅ Ticket closed successfully")
        else:
            results["closure_status"] = False
            results["closure_reason"] = "Escalated or low confidence score"
            print("   ℹ️  Ticket kept open (escalated or requires further action)")
        
        return {
            "success": True,
            "ticket_updated": results.get("update_status", False),
            "ticket_closed": results.get("closure_status", False),
            "update_results": results
        }


class CreateStage(WorkflowStage):
    """Stage 9: CREATE - Generate customer response"""
    
    def __init__(self):
        super().__init__(9, "CREATE", "✍️", "deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        # Prepare solution and context for response generation
        solution = state.decision_data.get("best_solution", {})
        escalated = state.decision_data.get("escalate", False)
        
        # Add escalation flag to solution
        solution["escalated"] = escalated
        
        customer_context = {
            "customer_name": state.customer_name,
            "customer_tier": state.enrichment_data.get("customer_tier", "standard"),
            "sla_hours": state.enrichment_data.get("sla_info", {}).get("sla_hours", 24),
            "ticket_id": state.ticket_id
        }
        
        # Determine tone based on customer tier and sentiment
        tone = "professional"  # default
        if customer_context["customer_tier"] == "premium":
            tone = "formal"
        elif state.parsed_data.get("sentiment") == "negative":
            tone = "formal"
        
        print(f"✍️  Generating response with {tone} tone...")
        print(f"   Solution: {solution.get('title', 'Unknown')}")
        print(f"   Escalated: {escalated}")
        
        # Generate response (COMMON server)
        response_result = await mcp_manager.execute_ability(
            "response_generation",
            solution=solution,
            customer_context=customer_context,
            tone=tone
        )
        
        if response_result.get("error"):
            return {"success": False, "error": f"Response generation failed: {response_result['error']}"}
        
        response_text = response_result.get("response_text", "")
        response_type = response_result.get("response_type", "acknowledgment")
        
        print("   ✅ Response generated successfully")
        print(f"   📧 Response type: {response_type}")
        print(f"   📝 Length: {len(response_text)} characters")
        
        # Preview response (first few lines)
        preview_lines = response_text.split('\n')[:3]
        print("   📖 Preview:")
        for line in preview_lines:
            if line.strip():
                print(f"      {line}")
        
        generated_response = {
            "response_text": response_text,
            "response_type": response_type,
            "tone": tone,
            "solution_reference": solution.get("title", ""),
            "escalated": escalated,
            "generated_at": datetime.now().isoformat()
        }
        
        return {
            "success": True,
            "response_generated": True,
            "generated_response": generated_response,
            "response_length": len(response_text)
        }


class DoStage(WorkflowStage):
    """Stage 10: DO - Execute API calls and trigger notifications"""
    
    def __init__(self):
        super().__init__(10, "DO", "🏃", "deterministic")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        results = {}
        
        # Prepare API calls based on solution and ticket status
        api_calls = []
        
        # Add CRM update call
        api_calls.append({
            "api_name": "crm_update",
            "endpoint": "/api/crm/customer/update",
            "method": "POST",
            "data": {
                "customer_email": state.email,
                "ticket_id": state.ticket_id,
                "status": "resolved" if state.ticket_updates else "in_progress",
                "solution_applied": state.decision_data.get("best_solution", {}).get("title", "")
            }
        })
        
        # Add order system call if needed
        if state.parsed_data.get("category") == "billing":
            api_calls.append({
                "api_name": "billing_system",
                "endpoint": "/api/billing/adjust",
                "method": "POST",
                "data": {
                    "customer_email": state.email,
                    "ticket_id": state.ticket_id,
                    "adjustment_type": "credit"
                }
            })
        
        print(f"🔧 Executing {len(api_calls)} API calls...")
        
        # Execute API calls (ATLAS server)
        if api_calls:
            api_result = await mcp_manager.execute_ability(
                "execute_api_calls",
                api_calls=api_calls,
                context={"ticket_id": state.ticket_id, "customer_tier": state.enrichment_data.get("customer_tier", "standard")}
            )
            
            if api_result.get("error"):
                print(f"   ⚠️  API execution failed: {api_result['error']}")
                results["api_execution"] = {"success": False, "error": api_result["error"]}
            else:
                execution_results = api_result.get("execution_results", [])
                success_count = api_result.get("success_count", 0)
                
                results["api_execution"] = {
                    "success": True,
                    "total_calls": len(api_calls),
                    "successful_calls": success_count,
                    "results": execution_results
                }
                
                print(f"   ✅ {success_count}/{len(api_calls)} API calls successful")
                for result in execution_results:
                    status_icon = "✅" if result["status"] == "success" else "❌"
                    print(f"      {status_icon} {result['api']}: {result['status']}")
        
        # Prepare notification
        notification_type = "resolution" if not state.decision_data.get("escalate", False) else "escalation"
        
        recipient = {
            "email": state.email,
            "name": state.customer_name
        }
        
        content = {
            "subject": f"Update on your support ticket {state.ticket_id}",
            "body": state.generated_response.get("response_text", "Your ticket has been updated."),
            "ticket_id": state.ticket_id
        }
        
        print(f"📧 Sending {notification_type} notification to {state.customer_name}...")
        
        # Trigger notifications (ATLAS server)
        notification_result = await mcp_manager.execute_ability(
            "trigger_notifications",
            notification_type=notification_type,
            recipient=recipient,
            content=content
        )
        
        if notification_result.get("error"):
            print(f"   ⚠️  Notification failed: {notification_result['error']}")
            results["notification"] = {"success": False, "error": notification_result["error"]}
        else:
            notification_sent = notification_result.get("notification_sent", False)
            delivery_status = notification_result.get("delivery_status", "unknown")
            
            results["notification"] = {
                "success": notification_sent,
                "delivery_status": delivery_status,
                "notification_type": notification_type
            }
            
            status_icon = "✅" if notification_sent else "❌"
            print(f"   {status_icon} Notification {delivery_status}")
        
        return {
            "success": True,
            "api_calls_executed": len(api_calls),
            "notification_sent": results.get("notification", {}).get("success", False),
            "execution_results": results
        }


class CompleteStage(WorkflowStage):
    """Stage 11: COMPLETE - Output final structured payload"""
    
    def __init__(self):
        super().__init__(11, "COMPLETE", "✅", "output_point")
    
    async def execute(self, state: CustomerSupportState, mcp_manager: MCPConnectionManager, **kwargs) -> Dict[str, Any]:
        self.log_stage_start(state)
        
        # Compile final payload with all workflow data
        final_payload = {
            "workflow_metadata": {
                "session_id": state.session_id,
                "ticket_id": state.ticket_id,
                "workflow_status": "completed",
                "total_stages": 11,
                "completed_at": datetime.now().isoformat(),
                "processing_time": self._calculate_processing_time(state),
                "agent_version": "Langie_v1.0"
            },
            
            "customer_information": {
                "customer_name": state.customer_name,
                "email": state.email,
                "account_id": state.account_id,
                "customer_tier": state.enrichment_data.get("customer_tier", "standard"),
                "sla_hours": state.enrichment_data.get("sla_info", {}).get("sla_hours", 24)
            },
            
            "request_analysis": {
                "original_query": state.query,
                "request_type": state.parsed_data.get("request_type", "unknown"),
                "category": state.parsed_data.get("category", "general"),
                "urgency": state.parsed_data.get("urgency", "normal"),
                "sentiment": state.parsed_data.get("sentiment", "neutral"),
                "entities_extracted": state.entities,
                "priority_score": state.flags_and_calculations.get("priority_score", 1),
                "flags": state.flags_and_calculations.get("flags", [])
            },
            
            "resolution_details": {
                "solution_found": bool(state.decision_data.get("best_solution")),
                "solution_title": state.decision_data.get("best_solution", {}).get("title", ""),
                "confidence_score": state.decision_data.get("confidence_score", 0),
                "escalated": state.decision_data.get("escalation_decision", {}).get("escalate", False),
                "escalation_reason": state.decision_data.get("escalation_decision", {}).get("escalation_reason", ""),
                "assigned_agent": state.decision_data.get("escalation_decision", {}).get("assigned_agent", None),
                "knowledge_base_articles": len(state.knowledge_base_results)
            },
            
            "actions_taken": {
                "ticket_updated": bool(state.ticket_updates),
                "ticket_closed": any(update.get("data", {}).get("ticket_closed", False) for update in state.ticket_updates),
                "response_generated": bool(state.generated_response),
                "api_calls_made": len(state.api_execution_results),
                "notifications_sent": len(state.notification_results)
            },
            
            "customer_communication": {
                "response_text": state.generated_response.get("response_text", ""),
                "response_type": state.generated_response.get("response_type", ""),
                "tone": state.generated_response.get("tone", "professional"),
                "clarification_questions_asked": len(state.human_responses)
            },
            
            "stage_execution_log": [
                {
                    "stage_number": entry["stage_number"],
                    "stage_name": entry["stage_name"],
                    "action": entry["action"],
                    "timestamp": entry["timestamp"]
                }
                for entry in state.stage_history
            ],
            
            "performance_metrics": {
                "total_mcp_calls": self._count_mcp_calls(state),
                "average_stage_time": self._calculate_average_stage_time(state),
                "success_rate": self._calculate_success_rate(state),
                "automation_level": self._calculate_automation_level(state)
            }
        }
        
        print("📋 Final payload compiled:")
        print(f"   🎫 Ticket: {final_payload['workflow_metadata']['ticket_id']}")
        print(f"   👤 Customer: {final_payload['customer_information']['customer_name']}")
        print(f"   🎯 Resolution: {final_payload['resolution_details']['solution_title']}")
        print(f"   📊 Confidence: {final_payload['resolution_details']['confidence_score']}%")
        print(f"   🚨 Escalated: {final_payload['resolution_details']['escalated']}")
        print(f"   ⏱️  Processing time: {final_payload['workflow_metadata']['processing_time']} seconds")
        print(f"   🤖 Automation level: {final_payload['performance_metrics']['automation_level']}%")
        
        # Store final payload in state
        state.final_payload = final_payload
        
        return {
            "success": True,
            "workflow_completed": True,
            "final_payload": final_payload,
            "summary": {
                "ticket_id": state.ticket_id,
                "customer_name": state.customer_name,
                "resolution_found": final_payload["resolution_details"]["solution_found"],
                "escalated": final_payload["resolution_details"]["escalated"],
                "processing_time": final_payload["workflow_metadata"]["processing_time"]
            }
        }
    
    def _calculate_processing_time(self, state: CustomerSupportState) -> float:
        """Calculate total processing time in seconds"""
        if not state.stage_history:
            return 0.0
        
        start_time = datetime.fromisoformat(state.created_at.replace('Z', '+00:00'))
        end_time = datetime.now()
        
        return (end_time - start_time).total_seconds()
    
    def _count_mcp_calls(self, state: CustomerSupportState) -> int:
        """Count total MCP calls made during workflow"""
        # This is a simplified count - in a real implementation, 
        # you'd track this more precisely
        call_count = 0
        
        # Estimate based on stages completed
        for entry in state.stage_history:
            if entry["action"] == "completed":
                stage_num = entry["stage_number"]
                if stage_num in [2, 3, 4, 5, 6, 7, 8, 9, 10]:  # Stages that make MCP calls
                    call_count += 2  # Average calls per stage
        
        return call_count
    
    def _calculate_average_stage_time(self, state: CustomerSupportState) -> float:
        """Calculate average time per stage"""
        completed_stages = [entry for entry in state.stage_history if entry["action"] == "completed"]
        
        if len(completed_stages) < 2:
            return 0.0
        
        total_time = self._calculate_processing_time(state)
        return total_time / len(completed_stages)
    
    def _calculate_success_rate(self, state: CustomerSupportState) -> float:
        """Calculate workflow success rate"""
        total_stages = 11
        completed_stages = len([entry for entry in state.stage_history if entry["action"] == "completed"])
        
        return (completed_stages / total_stages) * 100
    
    def _calculate_automation_level(self, state: CustomerSupportState) -> float:
        """Calculate level of automation achieved"""
        # Base automation level
        automation = 80.0
        
        # Reduce if escalated
        if state.decision_data.get("escalation_decision", {}).get("escalate", False):
            automation -= 30.0
        
        # Reduce if human interaction was required
        if state.human_responses:
            automation -= 10.0
        
        # Increase if high confidence resolution
        confidence = state.decision_data.get("confidence_score", 0)
        if confidence > 90:
            automation += 10.0
        
        return max(0.0, min(100.0, automation))


# Stage Registry - Maps stage numbers to stage classes
STAGE_REGISTRY = {
    1: IntakeStage,
    2: UnderstandStage,
    3: PrepareStage,
    4: AskStage,
    5: WaitStage,
    6: RetrieveStage,
    7: DecideStage,
    8: UpdateStage,
    9: CreateStage,
    10: DoStage,
    11: CompleteStage
}


def get_stage(stage_number: int) -> WorkflowStage:
    """Get stage instance by number"""
    if stage_number not in STAGE_REGISTRY:
        raise ValueError(f"Unknown stage number: {stage_number}")
    
    stage_class = STAGE_REGISTRY[stage_number]
    return stage_class()


def get_all_stages() -> List[WorkflowStage]:
    """Get all stage instances"""
    return [stage_class() for stage_class in STAGE_REGISTRY.values()]
