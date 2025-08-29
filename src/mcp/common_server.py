"""
Mock COMMON MCP Server - Internal Processing
Handles abilities that don't require external system integration like parsing, normalization, calculations
"""

import asyncio
import json
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import random


class MockCommonServer:
    """Mock COMMON MCP Server for internal processing abilities"""
    
    def __init__(self):
        self.server_name = "COMMON"
        self.host = "localhost"
        self.port = 8002
        self.capabilities = [
            "text_processing",
            "data_normalization",
            "calculations",
            "response_generation"
        ]
        
        # Internal processing templates and rules
        self.normalization_rules = self._initialize_normalization_rules()
        self.response_templates = self._initialize_response_templates()
        
    def _initialize_normalization_rules(self) -> Dict[str, Any]:
        """Initialize data normalization rules"""
        return {
            "date_formats": [
                r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
                r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
                r'\d{2}-\d{2}-\d{4}',  # MM-DD-YYYY
            ],
            "phone_formats": [
                r'\+\d{1,3}\s?\d{3,4}\s?\d{3,4}\s?\d{3,4}',  # International
                r'\(\d{3}\)\s?\d{3}-\d{4}',  # US format
                r'\d{3}-\d{3}-\d{4}',  # Simple US format
            ],
            "id_formats": {
                "ticket_id": r'TKT_\d+',
                "customer_id": r'CUST_\d+',
                "account_id": r'ACCT_\d+',
            }
        }
    
    def _initialize_response_templates(self) -> Dict[str, Any]:
        """Initialize response generation templates"""
        return {
            "greeting": {
                "formal": "Dear {customer_name},\n\nThank you for contacting our support team.",
                "casual": "Hi {customer_name},\n\nThanks for reaching out!",
                "professional": "Hello {customer_name},\n\nWe have received your inquiry and are here to help."
            },
            "resolution": {
                "password_reset": "We have initiated a password reset for your account. Please check your email for further instructions.",
                "billing": "We have reviewed your billing inquiry and will process any necessary adjustments within 2-3 business days.",
                "product_defect": "We have documented your product issue and will coordinate with our quality team for resolution.",
                "general": "We have reviewed your request and will take appropriate action to resolve your concern."
            },
            "closing": {
                "formal": "If you have any additional questions, please don't hesitate to contact us.\n\nBest regards,\nCustomer Support Team",
                "professional": "If you have any additional questions, please don't hesitate to contact us.\n\nBest regards,\nCustomer Support Team",
                "casual": "Let us know if you need anything else!\n\nThanks,\nSupport Team",
                "escalated": "This issue has been escalated to our specialized team who will contact you within {sla_hours} hours.\n\nRegards,\nCustomer Support"
            }
        }
    
    async def parse_request_text(self, raw_text: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Convert unstructured request to structured data"""
        await asyncio.sleep(0.2)  # Simulate processing time
        
        structured_data = {}
        confidence = 0.0
        
        # Extract key information using regex patterns
        text_lower = raw_text.lower()
        
        # Identify request type
        if any(word in text_lower for word in ["subpoena", "legal", "court", "lawsuit", "gdpr", "compliance", "investigation", "attorney", "lawyer"]):
            structured_data["request_type"] = "legal_compliance"
            structured_data["category"] = "legal"
            structured_data["requires_human"] = True
            structured_data["escalation_reason"] = "legal_compliance"
            confidence += 0.4
        elif any(word in text_lower for word in ["password", "login", "access", "forgot"]):
            structured_data["request_type"] = "authentication"
            structured_data["category"] = "account"
            confidence += 0.3
        elif any(word in text_lower for word in ["billing", "payment", "charge", "invoice"]):
            structured_data["request_type"] = "billing"
            structured_data["category"] = "billing"
            confidence += 0.3
        elif any(word in text_lower for word in ["broken", "defect", "not working", "issue"]):
            structured_data["request_type"] = "product_issue"
            structured_data["category"] = "product"
            confidence += 0.3
        else:
            structured_data["request_type"] = "general_inquiry"
            structured_data["category"] = "general"
            confidence += 0.1
        
        # Extract urgency indicators
        if any(word in text_lower for word in ["urgent", "asap", "immediately", "critical"]):
            structured_data["urgency"] = "high"
            confidence += 0.2
        elif any(word in text_lower for word in ["soon", "quickly", "priority"]):
            structured_data["urgency"] = "medium"
            confidence += 0.1
        else:
            structured_data["urgency"] = "normal"
        
        # Extract sentiment
        positive_words = ["please", "thank", "appreciate", "help"]
        negative_words = ["frustrated", "angry", "disappointed", "terrible"]
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if negative_count > positive_count:
            structured_data["sentiment"] = "negative"
        elif positive_count > negative_count:
            structured_data["sentiment"] = "positive"
        else:
            structured_data["sentiment"] = "neutral"
        
        confidence += 0.2
        
        # Extract any mentioned IDs or codes
        for id_type, pattern in self.normalization_rules["id_formats"].items():
            matches = re.findall(pattern, raw_text, re.IGNORECASE)
            if matches:
                structured_data[id_type] = matches[0]
                confidence += 0.1
        
        return {
            "structured_data": structured_data,
            "confidence": min(confidence, 1.0)
        }
    
    async def normalize_fields(self, raw_fields: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize dates, codes, IDs"""
        await asyncio.sleep(0.1)
        
        normalized_fields = {}
        
        for field_name, field_value in raw_fields.items():
            if field_value is None:
                normalized_fields[field_name] = None
                continue
                
            field_str = str(field_value)
            
            # Normalize dates
            if "date" in field_name.lower() or field_name.lower() in ["created_at", "updated_at"]:
                normalized_date = self._normalize_date(field_str)
                normalized_fields[field_name] = normalized_date
            
            # Normalize phone numbers
            elif "phone" in field_name.lower():
                normalized_phone = self._normalize_phone(field_str)
                normalized_fields[field_name] = normalized_phone
            
            # Normalize IDs
            elif field_name.lower().endswith("_id"):
                normalized_id = self._normalize_id(field_str, field_name)
                normalized_fields[field_name] = normalized_id
            
            # Normalize email
            elif "email" in field_name.lower():
                normalized_fields[field_name] = field_str.lower().strip()
            
            # Normalize text fields
            elif isinstance(field_value, str):
                normalized_fields[field_name] = field_str.strip()
            
            else:
                normalized_fields[field_name] = field_value
        
        return {
            "normalized_fields": normalized_fields
        }
    
    def _normalize_date(self, date_str: str) -> str:
        """Normalize date to ISO format"""
        # Try different date formats
        formats = [
            "%Y-%m-%d",
            "%m/%d/%Y",
            "%m-%d-%Y",
            "%d/%m/%Y",
            "%Y-%m-%d %H:%M:%S"
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        # If no format matches, return original
        return date_str
    
    def _normalize_phone(self, phone_str: str) -> str:
        """Normalize phone number"""
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone_str)
        
        # Format as (XXX) XXX-XXXX for US numbers
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        elif len(digits) == 11 and digits[0] == '1':
            return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        else:
            return phone_str  # Return original if can't normalize
    
    def _normalize_id(self, id_str: str, field_name: str) -> str:
        """Normalize ID fields"""
        id_str = id_str.strip().upper()
        
        # Add prefix if missing
        if field_name.lower() == "ticket_id" and not id_str.startswith("TKT_"):
            if id_str.isdigit():
                return f"TKT_{id_str}"
        elif field_name.lower() == "customer_id" and not id_str.startswith("CUST_"):
            if id_str.isdigit():
                return f"CUST_{id_str}"
        elif field_name.lower() == "account_id" and not id_str.startswith("ACCT_"):
            if id_str.isdigit():
                return f"ACCT_{id_str}"
        
        return id_str
    
    async def add_flags_calculations(self, ticket_data: Dict[str, Any], sla_info: Dict[str, Any]) -> Dict[str, Any]:
        """Compute priority or SLA risk"""
        await asyncio.sleep(0.1)
        
        priority_score = 1  # Default priority
        sla_risk = "low"
        flags = []
        
        # Calculate priority based on various factors
        urgency = ticket_data.get("urgency", "normal")
        customer_tier = sla_info.get("tier", "standard")
        category = ticket_data.get("category", "general")
        sentiment = ticket_data.get("sentiment", "neutral")
        
        # Base priority from urgency
        urgency_scores = {"low": 1, "normal": 2, "medium": 3, "high": 4, "critical": 5}
        priority_score = urgency_scores.get(urgency, 2)
        
        # Adjust for customer tier
        if customer_tier == "premium":
            priority_score += 1
            flags.append("premium_customer")
        elif customer_tier == "enterprise":
            priority_score += 2
            flags.append("enterprise_customer")
        
        # Adjust for category
        if category in ["billing", "account"]:
            priority_score += 1
            flags.append("account_related")
        
        # Adjust for sentiment
        if sentiment == "negative":
            priority_score += 1
            flags.append("negative_sentiment")
        
        # Cap priority at 5
        priority_score = min(priority_score, 5)
        
        # Calculate SLA risk
        sla_hours = sla_info.get("sla_hours", 24)
        current_time = datetime.now()
        
        if "created_at" in ticket_data:
            try:
                created_time = datetime.fromisoformat(ticket_data["created_at"].replace('Z', '+00:00'))
                hours_elapsed = (current_time - created_time).total_seconds() / 3600
                
                if hours_elapsed > sla_hours * 0.8:
                    sla_risk = "high"
                    flags.append("sla_risk_high")
                elif hours_elapsed > sla_hours * 0.5:
                    sla_risk = "medium"
                    flags.append("sla_risk_medium")
            except:
                pass  # If date parsing fails, keep default risk
        
        # Add additional flags based on content
        if ticket_data.get("request_type") == "product_issue":
            flags.append("product_issue")
        
        if priority_score >= 4:
            flags.append("high_priority")
        
        return {
            "priority_score": priority_score,
            "sla_risk": sla_risk,
            "flags": flags
        }
    
    async def solution_evaluation(self, solutions: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Score potential solutions 1-100"""
        await asyncio.sleep(0.2)
        
        scored_solutions = []
        best_solution = None
        best_score = 0
        
        for solution in solutions:
            score = 0
            
            # Base score from solution type
            solution_type = solution.get("type", "general")
            base_scores = {
                "knowledge_base": 85,
                "automated_fix": 90,
                "escalation": 70,
                "general": 60
            }
            score = base_scores.get(solution_type, 60)
            
            # Adjust score based on relevance
            relevance = solution.get("relevance_score", 0)
            score += relevance * 0.2
            
            # Adjust for solution complexity
            complexity = solution.get("complexity", "medium")
            if complexity == "low":
                score += 10
            elif complexity == "high":
                score -= 10
            
            # Adjust for customer context
            customer_tier = context.get("customer_tier", "standard")
            if customer_tier == "premium" and solution_type == "escalation":
                score += 15
            
            # Add some randomness to simulate real-world variability
            score += random.randint(-5, 5)
            
            # Cap score between 1 and 100
            score = max(1, min(100, score))
            
            scored_solution = {
                **solution,
                "confidence_score": score
            }
            scored_solutions.append(scored_solution)
            
            if score > best_score:
                best_score = score
                best_solution = scored_solution
        
        # Sort solutions by score
        scored_solutions.sort(key=lambda x: x["confidence_score"], reverse=True)
        
        return {
            "scored_solutions": scored_solutions,
            "best_solution": best_solution,
            "confidence_score": best_score
        }
    
    async def response_generation(self, solution: Dict[str, Any], customer_context: Dict[str, Any], tone: str = "professional") -> Dict[str, Any]:
        """Draft customer reply"""
        await asyncio.sleep(0.3)
        
        customer_name = customer_context.get("customer_name", "Valued Customer")
        category = solution.get("category", "general")
        escalated = solution.get("escalated", False)
        
        # Select appropriate templates
        greeting_template = self.response_templates["greeting"].get(tone, 
                           self.response_templates["greeting"]["professional"])
        
        resolution_template = self.response_templates["resolution"].get(category,
                             self.response_templates["resolution"]["general"])
        
        if escalated:
            closing_template = self.response_templates["closing"]["escalated"]
            sla_hours = customer_context.get("sla_hours", 24)
            closing_template = closing_template.format(sla_hours=sla_hours)
        else:
            closing_template = self.response_templates["closing"].get(tone,
                             self.response_templates["closing"]["professional"])
        
        # Construct response
        response_parts = [
            greeting_template.format(customer_name=customer_name),
            "",  # Empty line
            resolution_template,
            "",  # Empty line
            closing_template
        ]
        
        response_text = "\n".join(response_parts)
        
        # Determine response type
        if escalated:
            response_type = "escalation_notification"
        elif solution.get("confidence_score", 0) > 90:
            response_type = "resolution"
        else:
            response_type = "acknowledgment"
        
        return {
            "response_text": response_text,
            "response_type": response_type
        }
    
    async def call_ability(self, ability_name: str, **kwargs) -> Dict[str, Any]:
        """Generic ability caller for MCP integration"""
        ability_map = {
            "parse_request_text": self.parse_request_text,
            "normalize_fields": self.normalize_fields,
            "add_flags_calculations": self.add_flags_calculations,
            "solution_evaluation": self.solution_evaluation,
            "response_generation": self.response_generation
        }
        
        if ability_name not in ability_map:
            raise ValueError(f"Unknown ability: {ability_name}")
        
        return await ability_map[ability_name](**kwargs)
