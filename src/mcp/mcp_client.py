"""
MCP Client Integration
Handles communication with ATLAS and COMMON MCP servers
"""

import asyncio
import json
from typing import Dict, Any, Optional, List
from datetime import datetime

from .atlas_server import MockAtlasServer
from .common_server import MockCommonServer


class MCPClient:
    """Client for communicating with MCP servers"""
    
    def __init__(self):
        self.servers = {}
        self.connection_status = {}
        
        # Initialize mock servers
        self.atlas_server = MockAtlasServer()
        self.common_server = MockCommonServer()
        
        # Register servers
        self.servers["ATLAS"] = self.atlas_server
        self.servers["COMMON"] = self.common_server
        
        # Mark as connected (mock connection)
        self.connection_status["ATLAS"] = True
        self.connection_status["COMMON"] = True
    
    async def connect_to_server(self, server_name: str) -> bool:
        """Connect to an MCP server"""
        if server_name in self.servers:
            # Mock connection - in real implementation, this would establish actual connection
            self.connection_status[server_name] = True
            return True
        return False
    
    async def disconnect_from_server(self, server_name: str) -> bool:
        """Disconnect from an MCP server"""
        if server_name in self.connection_status:
            self.connection_status[server_name] = False
            return True
        return False
    
    def is_server_connected(self, server_name: str) -> bool:
        """Check if server is connected"""
        return self.connection_status.get(server_name, False)
    
    async def call_ability(self, server_name: str, ability_name: str, **kwargs) -> Dict[str, Any]:
        """Call an ability on a specific MCP server"""
        if not self.is_server_connected(server_name):
            raise ConnectionError(f"Server {server_name} is not connected")
        
        if server_name not in self.servers:
            raise ValueError(f"Unknown server: {server_name}")
        
        server = self.servers[server_name]
        
        try:
            # Log the ability call
            call_log = {
                "timestamp": datetime.now().isoformat(),
                "server": server_name,
                "ability": ability_name,
                "input_params": list(kwargs.keys())
            }
            
            # Call the ability
            result = await server.call_ability(ability_name, **kwargs)
            
            # Add metadata to result
            result["_mcp_metadata"] = {
                "server": server_name,
                "ability": ability_name,
                "timestamp": call_log["timestamp"],
                "success": True
            }
            
            return result
            
        except Exception as e:
            # Log error and return error response
            error_result = {
                "error": str(e),
                "error_type": type(e).__name__,
                "_mcp_metadata": {
                    "server": server_name,
                    "ability": ability_name,
                    "timestamp": datetime.now().isoformat(),
                    "success": False
                }
            }
            return error_result
    
    async def get_server_capabilities(self, server_name: str) -> Dict[str, Any]:
        """Get capabilities of a specific server"""
        if server_name not in self.servers:
            return {"error": f"Unknown server: {server_name}"}
        
        server = self.servers[server_name]
        return {
            "server_name": server.server_name,
            "host": server.host,
            "port": server.port,
            "capabilities": server.capabilities,
            "connected": self.is_server_connected(server_name)
        }
    
    async def list_all_servers(self) -> Dict[str, Any]:
        """List all available servers and their status"""
        servers_info = {}
        
        for server_name in self.servers:
            servers_info[server_name] = await self.get_server_capabilities(server_name)
        
        return servers_info
    
    async def health_check(self, server_name: str = None) -> Dict[str, Any]:
        """Perform health check on servers"""
        if server_name:
            # Check specific server
            if server_name not in self.servers:
                return {"server": server_name, "status": "unknown", "error": "Server not found"}
            
            try:
                # Simple health check - try to get server info
                capabilities = await self.get_server_capabilities(server_name)
                return {
                    "server": server_name,
                    "status": "healthy" if capabilities.get("connected") else "disconnected",
                    "capabilities_count": len(capabilities.get("capabilities", []))
                }
            except Exception as e:
                return {
                    "server": server_name,
                    "status": "error",
                    "error": str(e)
                }
        else:
            # Check all servers
            health_status = {}
            for server_name in self.servers:
                health_status[server_name] = await self.health_check(server_name)
            
            return health_status
    
    def get_ability_routing(self, ability_name: str) -> Optional[str]:
        """Get the appropriate server for a given ability"""
        # Define ability routing based on configuration
        atlas_abilities = {
            "extract_entities",
            "enrich_records", 
            "clarify_question",
            "extract_answer",
            "knowledge_base_search",
            "escalation_decision",
            "update_ticket",
            "close_ticket",
            "execute_api_calls",
            "trigger_notifications"
        }
        
        common_abilities = {
            "parse_request_text",
            "normalize_fields",
            "add_flags_calculations",
            "solution_evaluation",
            "response_generation"
        }
        
        if ability_name in atlas_abilities:
            return "ATLAS"
        elif ability_name in common_abilities:
            return "COMMON"
        else:
            return None
    
    async def route_ability_call(self, ability_name: str, **kwargs) -> Dict[str, Any]:
        """Automatically route ability call to appropriate server"""
        server_name = self.get_ability_routing(ability_name)
        
        if not server_name:
            return {
                "error": f"No server found for ability: {ability_name}",
                "error_type": "RoutingError",
                "_mcp_metadata": {
                    "ability": ability_name,
                    "timestamp": datetime.now().isoformat(),
                    "success": False
                }
            }
        
        return await self.call_ability(server_name, ability_name, **kwargs)


class MCPConnectionManager:
    """Manages MCP client connections and provides high-level interface"""
    
    def __init__(self):
        self.client = MCPClient()
        self.call_history = []
        self.max_history = 1000
    
    async def initialize(self) -> bool:
        """Initialize MCP connections"""
        try:
            # Connect to all servers
            atlas_connected = await self.client.connect_to_server("ATLAS")
            common_connected = await self.client.connect_to_server("COMMON")
            
            return atlas_connected and common_connected
        except Exception as e:
            print(f"Failed to initialize MCP connections: {e}")
            return False
    
    async def execute_ability(self, ability_name: str, **kwargs) -> Dict[str, Any]:
        """Execute an ability with automatic routing and logging"""
        start_time = datetime.now()
        
        try:
            result = await self.client.route_ability_call(ability_name, **kwargs)
            
            # Log the call
            call_record = {
                "timestamp": start_time.isoformat(),
                "ability": ability_name,
                "server": result.get("_mcp_metadata", {}).get("server", "unknown"),
                "success": result.get("_mcp_metadata", {}).get("success", False),
                "duration_ms": (datetime.now() - start_time).total_seconds() * 1000,
                "input_params": list(kwargs.keys())
            }
            
            self._add_to_history(call_record)
            
            return result
            
        except Exception as e:
            # Log error
            error_record = {
                "timestamp": start_time.isoformat(),
                "ability": ability_name,
                "success": False,
                "error": str(e),
                "duration_ms": (datetime.now() - start_time).total_seconds() * 1000
            }
            
            self._add_to_history(error_record)
            raise
    
    def _add_to_history(self, record: Dict[str, Any]):
        """Add call record to history"""
        self.call_history.append(record)
        
        # Trim history if too long
        if len(self.call_history) > self.max_history:
            self.call_history = self.call_history[-self.max_history:]
    
    def get_call_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent call history"""
        return self.call_history[-limit:]
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        if not self.call_history:
            return {"total_calls": 0}
        
        successful_calls = [call for call in self.call_history if call.get("success", False)]
        failed_calls = [call for call in self.call_history if not call.get("success", False)]
        
        durations = [call.get("duration_ms", 0) for call in successful_calls]
        avg_duration = sum(durations) / len(durations) if durations else 0
        
        # Count calls by server
        server_counts = {}
        for call in self.call_history:
            server = call.get("server", "unknown")
            server_counts[server] = server_counts.get(server, 0) + 1
        
        return {
            "total_calls": len(self.call_history),
            "successful_calls": len(successful_calls),
            "failed_calls": len(failed_calls),
            "success_rate": len(successful_calls) / len(self.call_history) * 100,
            "average_duration_ms": avg_duration,
            "calls_by_server": server_counts
        }
    
    async def shutdown(self):
        """Shutdown MCP connections"""
        try:
            await self.client.disconnect_from_server("ATLAS")
            await self.client.disconnect_from_server("COMMON")
        except Exception as e:
            print(f"Error during shutdown: {e}")
