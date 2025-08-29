"""
Structured Logging Utilities for LangGraph Agent
Provides comprehensive logging for workflow execution, stage transitions, and MCP calls
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text


class StructuredLogger:
    """Structured logger for the LangGraph agent with rich console output"""
    
    def __init__(self, logger_name: str = "LangieAgent"):
        self.logger_name = logger_name
        self.console = Console()
        
        # Configure basic logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(logger_name)
        
        # Tracking
        self.workflow_start_time = None
        self.stage_logs = []
        self.mcp_call_logs = []
    
    def log_workflow_start(self, ticket_id: str, customer_name: str, input_data: Dict[str, Any]):
        """Log workflow start"""
        self.workflow_start_time = datetime.now()
        
        log_data = {
            "event": "workflow_started",
            "ticket_id": ticket_id,
            "customer_name": customer_name,
            "input_fields": list(input_data.keys()),
            "timestamp": self.workflow_start_time.isoformat()
        }
        self.logger.info(json.dumps(log_data))
        
        # Rich console output
        panel = Panel(
            f"🚀 [bold green]Workflow Started[/bold green]\n"
            f"🎫 Ticket: {ticket_id}\n"
            f"👤 Customer: {customer_name}\n"
            f"📝 Fields: {', '.join(input_data.keys())}",
            title="Langie Agent",
            border_style="green"
        )
        self.console.print(panel)
    
    def log_stage_transition(self, stage_number: int, stage_name: str, ticket_id: str, customer_name: str):
        """Log stage transition"""
        timestamp = datetime.now()
        
        log_data = {
            "event": "stage_transition",
            "stage_number": stage_number,
            "stage_name": stage_name,
            "ticket_id": ticket_id,
            "customer_name": customer_name,
            "timestamp": timestamp.isoformat()
        }
        self.logger.info(json.dumps(log_data))
        
        # Add to stage logs
        self.stage_logs.append({
            "stage_number": stage_number,
            "stage_name": stage_name,
            "action": "transition",
            "timestamp": timestamp.isoformat(),
            "ticket_id": ticket_id
        })
    
    def log_stage_completion(self, stage_number: int, stage_name: str, success: bool, result: Dict[str, Any]):
        """Log stage completion"""
        timestamp = datetime.now()
        
        log_data = {
            "event": "stage_completed",
            "stage_number": stage_number,
            "stage_name": stage_name,
            "success": success,
            "result_keys": list(result.keys()) if isinstance(result, dict) else [],
            "timestamp": timestamp.isoformat()
        }
        self.logger.info(json.dumps(log_data))
        
        # Add to stage logs
        self.stage_logs.append({
            "stage_number": stage_number,
            "stage_name": stage_name,
            "action": "completed",
            "success": success,
            "timestamp": timestamp.isoformat(),
            "result_summary": self._summarize_result(result)
        })
        
        # Rich console output
        status_icon = "✅" if success else "❌"
        status_color = "green" if success else "red"
        
        self.console.print(f"{status_icon} [bold {status_color}]Stage {stage_number}: {stage_name}[/bold {status_color}] - {'Success' if success else 'Failed'}")
    
    def log_mcp_call(self, server_name: str, ability_name: str, success: bool, duration_ms: float, result_summary: str = ""):
        """Log MCP ability call"""
        timestamp = datetime.now()
        
        log_data = {
            "event": "mcp_call",
            "server_name": server_name,
            "ability_name": ability_name,
            "success": success,
            "duration_ms": duration_ms,
            "result_summary": result_summary,
            "timestamp": timestamp.isoformat()
        }
        self.logger.info(json.dumps(log_data))
        
        # Add to MCP call logs
        self.mcp_call_logs.append({
            "server_name": server_name,
            "ability_name": ability_name,
            "success": success,
            "duration_ms": duration_ms,
            "timestamp": timestamp.isoformat(),
            "result_summary": result_summary
        })
    
    def log_workflow_completion(self, ticket_id: str, customer_name: str, processing_time: float, escalated: bool):
        """Log workflow completion"""
        timestamp = datetime.now()
        
        log_data = {
            "event": "workflow_completed",
            "ticket_id": ticket_id,
            "customer_name": customer_name,
            "processing_time": processing_time,
            "escalated": escalated,
            "total_stages": len(self.stage_logs),
            "total_mcp_calls": len(self.mcp_call_logs),
            "timestamp": timestamp.isoformat()
        }
        self.logger.info(json.dumps(log_data))
        
        # Rich console output
        status_color = "yellow" if escalated else "green"
        status_text = "Escalated" if escalated else "Resolved"
        
        panel = Panel(
            f"🎉 [bold {status_color}]Workflow Completed - {status_text}[/bold {status_color}]\n"
            f"🎫 Ticket: {ticket_id}\n"
            f"👤 Customer: {customer_name}\n"
            f"⏱️  Processing time: {processing_time:.2f}s\n"
            f"📊 Stages executed: {len(self.stage_logs)}\n"
            f"🔧 MCP calls made: {len(self.mcp_call_logs)}",
            title="Workflow Complete",
            border_style=status_color
        )
        self.console.print(panel)
    
    def log_error(self, error_message: str, context: Dict[str, Any] = None):
        """Log error with context"""
        log_data = {
            "event": "error_occurred",
            "error_message": error_message,
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        }
        self.logger.error(json.dumps(log_data))
        
        # Rich console output
        self.console.print(f"❌ [bold red]Error:[/bold red] {error_message}")
        if context:
            self.console.print(f"   Context: {context}")
    
    def log_human_interaction(self, stage_name: str, questions: list, response: str = None):
        """Log human interaction"""
        log_data = {
            "event": "human_interaction",
            "stage_name": stage_name,
            "questions_count": len(questions),
            "has_response": bool(response),
            "timestamp": datetime.now().isoformat()
        }
        self.logger.info(json.dumps(log_data))
        
        # Rich console output
        self.console.print(f"👤 [bold blue]Human Interaction Required[/bold blue] - {stage_name}")
        for i, question in enumerate(questions, 1):
            self.console.print(f"   {i}. {question.get('question', 'Unknown question')}")
        
        if response:
            self.console.print(f"   💬 Response: {response}")
    
    def generate_execution_report(self) -> Dict[str, Any]:
        """Generate comprehensive execution report"""
        if not self.workflow_start_time:
            return {"error": "No workflow execution data available"}
        
        total_time = (datetime.now() - self.workflow_start_time).total_seconds()
        
        # Stage statistics
        successful_stages = [log for log in self.stage_logs if log.get("success", True)]
        failed_stages = [log for log in self.stage_logs if not log.get("success", True)]
        
        # MCP call statistics
        successful_mcp_calls = [log for log in self.mcp_call_logs if log.get("success", True)]
        failed_mcp_calls = [log for log in self.mcp_call_logs if not log.get("success", True)]
        
        # Calculate average durations
        mcp_durations = [log.get("duration_ms", 0) for log in self.mcp_call_logs]
        avg_mcp_duration = sum(mcp_durations) / len(mcp_durations) if mcp_durations else 0
        
        return {
            "execution_summary": {
                "total_execution_time": total_time,
                "workflow_start": self.workflow_start_time.isoformat(),
                "workflow_end": datetime.now().isoformat()
            },
            "stage_statistics": {
                "total_stages": len(self.stage_logs),
                "successful_stages": len(successful_stages),
                "failed_stages": len(failed_stages),
                "success_rate": len(successful_stages) / len(self.stage_logs) * 100 if self.stage_logs else 0
            },
            "mcp_statistics": {
                "total_mcp_calls": len(self.mcp_call_logs),
                "successful_calls": len(successful_mcp_calls),
                "failed_calls": len(failed_mcp_calls),
                "average_duration_ms": avg_mcp_duration,
                "success_rate": len(successful_mcp_calls) / len(self.mcp_call_logs) * 100 if self.mcp_call_logs else 0
            },
            "detailed_logs": {
                "stage_logs": self.stage_logs,
                "mcp_call_logs": self.mcp_call_logs
            }
        }
    
    def display_execution_summary(self):
        """Display execution summary in rich table format"""
        if not self.stage_logs:
            self.console.print("No execution data available")
            return
        
        # Stage execution table
        stage_table = Table(title="Stage Execution Summary")
        stage_table.add_column("Stage", style="cyan", no_wrap=True)
        stage_table.add_column("Name", style="magenta")
        stage_table.add_column("Status", style="green")
        stage_table.add_column("Timestamp", style="blue")
        
        for log in self.stage_logs:
            if log["action"] == "completed":
                status = "✅ Success" if log.get("success", True) else "❌ Failed"
                stage_table.add_row(
                    str(log["stage_number"]),
                    log["stage_name"],
                    status,
                    log["timestamp"]
                )
        
        self.console.print(stage_table)
        
        # MCP calls table
        if self.mcp_call_logs:
            mcp_table = Table(title="MCP Call Summary")
            mcp_table.add_column("Server", style="cyan")
            mcp_table.add_column("Ability", style="magenta")
            mcp_table.add_column("Status", style="green")
            mcp_table.add_column("Duration (ms)", style="yellow")
            
            for log in self.mcp_call_logs:
                status = "✅ Success" if log.get("success", True) else "❌ Failed"
                mcp_table.add_row(
                    log["server_name"],
                    log["ability_name"],
                    status,
                    f"{log.get('duration_ms', 0):.1f}"
                )
            
            self.console.print(mcp_table)
    
    def _summarize_result(self, result: Any) -> str:
        """Create a brief summary of stage result"""
        if isinstance(result, dict):
            if "success" in result:
                return f"Success: {result['success']}"
            elif "error" in result:
                return f"Error: {result['error'][:50]}..."
            else:
                return f"Keys: {', '.join(list(result.keys())[:3])}"
        else:
            return str(type(result).__name__)
    
    def save_logs_to_file(self, filepath: str):
        """Save all logs to JSON file"""
        report = self.generate_execution_report()
        
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.console.print(f"📁 Logs saved to: {filepath}")
    
    def reset_logs(self):
        """Reset all logs for new workflow"""
        self.workflow_start_time = None
        self.stage_logs = []
        self.mcp_call_logs = []


# Global logger instance
_global_logger = None

def get_logger(name: str = "LangieAgent") -> StructuredLogger:
    """Get global logger instance"""
    global _global_logger
    if _global_logger is None:
        _global_logger = StructuredLogger(name)
    return _global_logger
