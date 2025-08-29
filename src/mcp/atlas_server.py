"""
Mock ATLAS MCP Server - External System Interactions
Handles abilities that require external system integration like knowledge base, CRM, notifications
"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import random


class MockAtlasServer:
    """Mock ATLAS MCP Server for external system interactions"""
    
    def __init__(self):
        self.server_name = "ATLAS"
        self.host = "localhost"
        self.port = 8001
        self.capabilities = [
            "external_api_calls",
            "knowledge_base_access", 
            "crm_integration",
            "notification_services"
        ]
        
        # Mock data stores
        self.knowledge_base = self._initialize_knowledge_base()
        self.customer_database = self._initialize_customer_db()
        self.ticket_system = {}
        
    def _initialize_knowledge_base(self) -> Dict[str, Any]:
        """Initialize mock knowledge base with sample articles"""
        return {
            "password_reset": {
                "title": "How to Reset Your Password",
                "content": "To reset your password, go to login page and click 'Forgot Password'",
                "category": "account",
                "relevance_keywords": ["password", "reset", "login", "forgot"],
                "solution_score": 95
            },
            "billing_issue": {
                "title": "Billing and Payment Issues",
                "content": "For billing issues, check your payment method and contact billing support",
                "category": "billing",
                "relevance_keywords": ["billing", "payment", "charge", "invoice"],
                "solution_score": 88
            },
            "product_defect": {
                "title": "Product Defect Reporting",
                "content": "Report product defects through our quality assurance portal",
                "category": "product",
                "relevance_keywords": ["defect", "broken", "quality", "issue"],
                "solution_score": 75
            }
        }
    
    def _initialize_customer_db(self) -> Dict[str, Any]:
        """Initialize mock customer database"""
        return {
            "john.doe@email.com": {
                "customer_id": "CUST_001",
                "name": "John Doe",
                "tier": "premium",
                "sla_hours": 4,
                "historical_tickets": [
                    {"ticket_id": "TKT_001", "status": "resolved", "category": "billing"},
                    {"ticket_id": "TKT_002", "status": "resolved", "category": "account"}
                ]
            },
            "jane.smith@email.com": {
                "customer_id": "CUST_002", 
                "name": "Jane Smith",
                "tier": "standard",
                "sla_hours": 24,
                "historical_tickets": []
            }
        }
    
    async def extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, Any]:
        """Extract entities from text using mock NLP"""
        await asyncio.sleep(0.1)  # Simulate processing time
        
        entities = {}
        confidence_scores = {}
        
        # Mock entity extraction logic
        text_lower = text.lower()
        
        if "product" in entity_types:
            if "password" in text_lower:
                entities["product"] = "Authentication System"
                confidence_scores["product"] = 0.9
            elif "billing" in text_lower or "payment" in text_lower:
                entities["product"] = "Billing System"
                confidence_scores["product"] = 0.85
            else:
                entities["product"] = "General Product"
                confidence_scores["product"] = 0.6
        
        if "account" in entity_types:
            # Extract email-like patterns
            import re
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, text)
            if emails:
                entities["account"] = emails[0]
                confidence_scores["account"] = 0.95
        
        if "dates" in entity_types:
            # Mock date extraction
            if "yesterday" in text_lower or "today" in text_lower:
                entities["dates"] = [datetime.now().strftime("%Y-%m-%d")]
                confidence_scores["dates"] = 0.8
        
        return {
            "entities": entities,
            "confidence_scores": confidence_scores
        }
    
    async def enrich_records(self, customer_id: str, ticket_id: str) -> Dict[str, Any]:
        """Enrich customer records with SLA and historical data"""
        await asyncio.sleep(0.2)  # Simulate database lookup
        
        # Find customer by email (simplified lookup)
        customer_data = None
        for email, data in self.customer_database.items():
            if data["customer_id"] == customer_id or email == customer_id:
                customer_data = data
                break
        
        if not customer_data:
            # Default data for unknown customers
            customer_data = {
                "customer_id": customer_id,
                "tier": "standard",
                "sla_hours": 24,
                "historical_tickets": []
            }
        
        sla_deadline = datetime.now() + timedelta(hours=customer_data["sla_hours"])
        
        return {
            "sla_info": {
                "tier": customer_data["tier"],
                "sla_hours": customer_data["sla_hours"],
                "deadline": sla_deadline.isoformat()
            },
            "historical_tickets": customer_data["historical_tickets"],
            "customer_tier": customer_data["tier"]
        }
    
    async def clarify_question(self, missing_fields: List[str], context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate clarification questions for missing information"""
        await asyncio.sleep(0.1)
        
        question_templates = {
            "account_id": "Could you please provide your account ID or username?",
            "product_category": "Which product or service is this inquiry related to?",
            "error_details": "Can you describe the specific error message or issue you're experiencing?",
            "steps_taken": "What troubleshooting steps have you already tried?",
            "urgency": "How urgent is this issue for your business operations?"
        }
        
        questions = []
        for field in missing_fields:
            if field in question_templates:
                questions.append({
                    "field": field,
                    "question": question_templates[field],
                    "type": "text"
                })
            else:
                questions.append({
                    "field": field,
                    "question": f"Please provide information about: {field}",
                    "type": "text"
                })
        
        return {
            "clarification_questions": questions,
            "question_type": "information_gathering"
        }
    
    async def extract_answer(self, raw_response: str, expected_format: str) -> Dict[str, Any]:
        """Extract structured data from human response"""
        await asyncio.sleep(0.1)
        
        # Mock answer extraction logic
        extracted_data = {}
        
        if expected_format == "account_id":
            # Extract account-like patterns
            import re
            account_pattern = r'\b(ACCT_\w+|\w+@\w+\.\w+|\d{6,})\b'
            matches = re.findall(account_pattern, raw_response)
            if matches:
                extracted_data["account_id"] = matches[0]
        
        elif expected_format == "product_category":
            categories = ["billing", "account", "product", "technical", "general"]
            response_lower = raw_response.lower()
            for category in categories:
                if category in response_lower:
                    extracted_data["product_category"] = category
                    break
        
        else:
            # Generic extraction
            extracted_data["response"] = raw_response.strip()
        
        validation_status = len(extracted_data) > 0
        
        return {
            "extracted_data": extracted_data,
            "validation_status": validation_status
        }
    
    async def knowledge_base_search(self, query: str, categories: List[str] = None) -> Dict[str, Any]:
        """Search knowledge base for relevant articles"""
        await asyncio.sleep(0.3)  # Simulate search time
        
        query_lower = query.lower()
        search_results = []
        relevance_scores = []
        
        for article_id, article in self.knowledge_base.items():
            relevance_score = 0
            
            # Check category match
            if categories and article["category"] in categories:
                relevance_score += 20
            
            # Check keyword matches
            for keyword in article["relevance_keywords"]:
                if keyword in query_lower:
                    relevance_score += 15
            
            # Check title/content matches
            if any(word in article["title"].lower() for word in query_lower.split()):
                relevance_score += 10
            
            if relevance_score > 0:
                search_results.append({
                    "article_id": article_id,
                    "title": article["title"],
                    "content": article["content"],
                    "category": article["category"],
                    "solution_score": article["solution_score"]
                })
                relevance_scores.append(relevance_score)
        
        # Sort by relevance
        if search_results:
            sorted_results = sorted(zip(search_results, relevance_scores), 
                                  key=lambda x: x[1], reverse=True)
            search_results = [result[0] for result in sorted_results]
            relevance_scores = [result[1] for result in sorted_results]
        
        return {
            "search_results": search_results,
            "relevance_scores": relevance_scores
        }
    
    async def escalation_decision(self, solution_score: int, complexity: str, customer_tier: str, **kwargs) -> Dict[str, Any]:
        """Make escalation decision based on solution score and context"""
        await asyncio.sleep(0.1)
        
        escalate = False
        escalation_reason = ""
        assigned_agent = None
        
        # Check for legal compliance issues (mandatory escalation)
        escalation_reason_context = kwargs.get("escalation_reason", "")
        category = kwargs.get("category", "")
        
        if escalation_reason_context == "legal_compliance" or category == "legal":
            escalate = True
            escalation_reason = "Legal compliance issue - mandatory human intervention required"
            assigned_agent = "legal_team_001"
        
        # Standard escalation logic
        elif solution_score < 90:
            escalate = True
            escalation_reason = f"Low solution confidence: {solution_score}%"
        
        elif complexity == "high" and customer_tier == "premium":
            escalate = True
            escalation_reason = "High complexity issue for premium customer"
        
        if escalate and not assigned_agent:
            # Assign to appropriate agent based on tier
            if customer_tier == "premium":
                assigned_agent = "senior_agent_001"
            else:
                assigned_agent = "agent_002"
        
        return {
            "escalate": escalate,
            "escalation_reason": escalation_reason,
            "assigned_agent": assigned_agent
        }
    
    async def update_ticket(self, ticket_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update ticket in mock ticket system"""
        await asyncio.sleep(0.2)
        
        if ticket_id not in self.ticket_system:
            self.ticket_system[ticket_id] = {
                "ticket_id": ticket_id,
                "created_at": datetime.now().isoformat(),
                "status": "open"
            }
        
        # Apply updates
        self.ticket_system[ticket_id].update(updates)
        self.ticket_system[ticket_id]["updated_at"] = datetime.now().isoformat()
        
        return {
            "update_status": True,
            "updated_fields": updates
        }
    
    async def close_ticket(self, ticket_id: str, resolution: Dict[str, Any]) -> Dict[str, Any]:
        """Close ticket with resolution details"""
        await asyncio.sleep(0.1)
        
        if ticket_id in self.ticket_system:
            self.ticket_system[ticket_id].update({
                "status": "closed",
                "resolution": resolution,
                "closed_at": datetime.now().isoformat()
            })
            closure_status = True
        else:
            closure_status = False
        
        return {
            "closure_status": closure_status,
            "closure_timestamp": datetime.now().isoformat()
        }
    
    async def execute_api_calls(self, api_calls: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute external API calls"""
        await asyncio.sleep(0.5)  # Simulate API call time
        
        execution_results = []
        success_count = 0
        
        for api_call in api_calls:
            # Mock API execution
            result = {
                "api": api_call.get("api_name", "unknown"),
                "status": "success" if random.random() > 0.1 else "failed",
                "response": {"message": "API call executed successfully"},
                "timestamp": datetime.now().isoformat()
            }
            
            if result["status"] == "success":
                success_count += 1
            
            execution_results.append(result)
        
        return {
            "execution_results": execution_results,
            "success_count": success_count
        }
    
    async def trigger_notifications(self, notification_type: str, recipient: Dict[str, Any], content: Dict[str, Any]) -> Dict[str, Any]:
        """Send notifications to customers"""
        await asyncio.sleep(0.3)
        
        # Mock notification sending
        notification_sent = random.random() > 0.05  # 95% success rate
        delivery_status = "delivered" if notification_sent else "failed"
        
        # Log notification (in real system, this would integrate with email/SMS services)
        notification_log = {
            "type": notification_type,
            "recipient": recipient.get("email", "unknown"),
            "subject": content.get("subject", "Customer Support Update"),
            "sent_at": datetime.now().isoformat(),
            "status": delivery_status
        }
        
        return {
            "notification_sent": notification_sent,
            "delivery_status": delivery_status
        }
    
    async def call_ability(self, ability_name: str, **kwargs) -> Dict[str, Any]:
        """Generic ability caller for MCP integration"""
        ability_map = {
            "extract_entities": self.extract_entities,
            "enrich_records": self.enrich_records,
            "clarify_question": self.clarify_question,
            "extract_answer": self.extract_answer,
            "knowledge_base_search": self.knowledge_base_search,
            "escalation_decision": self.escalation_decision,
            "update_ticket": self.update_ticket,
            "close_ticket": self.close_ticket,
            "execute_api_calls": self.execute_api_calls,
            "trigger_notifications": self.trigger_notifications
        }
        
        if ability_name not in ability_map:
            raise ValueError(f"Unknown ability: {ability_name}")
        
        return await ability_map[ability_name](**kwargs)
