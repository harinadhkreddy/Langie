#!/usr/bin/env python3
"""
Debug test script for LangGraph Customer Support Agent
"""

import sys
import traceback
import asyncio
from pathlib import Path

# Add src to path
sys.path.append('src')
sys.path.append('.')

def test_imports():
    """Test all imports"""
    print("🧪 Testing imports...")
    
    try:
        from src.agent.state_manager import StateManager
        print("✅ StateManager imported")
    except Exception as e:
        print(f"❌ StateManager import failed: {e}")
        traceback.print_exc()
        return False
    
    try:
        from src.mcp.mcp_client import MCPConnectionManager
        print("✅ MCPConnectionManager imported")
    except Exception as e:
        print(f"❌ MCPConnectionManager import failed: {e}")
        traceback.print_exc()
        return False
    
    try:
        from src.utils.simple_langgraph import StateGraph, END, MemorySaver
        print("✅ Simple LangGraph imported")
    except Exception as e:
        print(f"❌ Simple LangGraph import failed: {e}")
        traceback.print_exc()
        return False
    
    try:
        from src.agent.stage_definitions import get_stage, STAGE_REGISTRY
        print("✅ Stage definitions imported")
    except Exception as e:
        print(f"❌ Stage definitions import failed: {e}")
        traceback.print_exc()
        return False
    
    try:
        # Try without rich first
        import logging
        
        class SimpleLogger:
            def __init__(self, name):
                self.logger = logging.getLogger(name)
                logging.basicConfig(level=logging.INFO)
            
            def log_stage_transition(self, *args, **kwargs):
                self.logger.info(f"Stage transition: {args}")
            
            def log_stage_completion(self, *args, **kwargs):
                self.logger.info(f"Stage completion: {args}")
            
            def log_error(self, *args, **kwargs):
                self.logger.error(f"Error: {args}")
            
            def log_workflow_completion(self, *args, **kwargs):
                self.logger.info(f"Workflow completion: {args}")
        
        print("✅ Simple logger created")
    except Exception as e:
        print(f"❌ Logger creation failed: {e}")
        traceback.print_exc()
        return False
    
    return True

def test_config():
    """Test configuration loading"""
    print("\n🧪 Testing configuration...")
    
    try:
        import yaml
        config_path = Path("config/agent_config.yaml")
        
        if not config_path.exists():
            print(f"❌ Config file not found: {config_path}")
            return False
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        print(f"✅ Config loaded with {len(config.get('stages', {}))} stages")
        print(f"   Stages keys: {list(config.get('stages', {}).keys())}")
        
        # Check if stages are properly formatted
        for stage_key, stage_config in config.get('stages', {}).items():
            try:
                stage_num = int(stage_key)
                stage_name = stage_config.get('name', 'Unknown')
                print(f"   Stage {stage_num}: {stage_name}")
            except Exception as e:
                print(f"   ❌ Invalid stage key '{stage_key}': {e}")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Config test failed: {e}")
        traceback.print_exc()
        return False

async def test_agent_creation():
    """Test agent creation"""
    print("\n🧪 Testing agent creation...")
    
    try:
        # Import with fallback logger
        import yaml
        from src.agent.state_manager import StateManager
        from src.mcp.mcp_client import MCPConnectionManager
        from src.utils.simple_langgraph import StateGraph, END, MemorySaver
        from src.agent.stage_definitions import get_stage
        
        # Simple logger fallback
        import logging
        
        class SimpleLogger:
            def __init__(self, name):
                self.logger = logging.getLogger(name)
                logging.basicConfig(level=logging.INFO)
            
            def log_stage_transition(self, *args, **kwargs):
                self.logger.info(f"Stage transition: {args}")
            
            def log_stage_completion(self, *args, **kwargs):
                self.logger.info(f"Stage completion: {args}")
            
            def log_error(self, *args, **kwargs):
                self.logger.error(f"Error: {args}")
            
            def log_workflow_completion(self, *args, **kwargs):
                self.logger.info(f"Workflow completion: {args}")
        
        # Load config
        config_path = Path("config/agent_config.yaml")
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        print("✅ Config loaded")
        
        # Initialize components
        state_manager = StateManager()
        mcp_manager = MCPConnectionManager()
        logger = SimpleLogger("TestAgent")
        
        print("✅ Components initialized")
        
        # Test MCP initialization
        mcp_initialized = await mcp_manager.initialize()
        print(f"✅ MCP initialized: {mcp_initialized}")
        
        # Test stage creation
        for stage_key in config['stages'].keys():
            stage_num = int(stage_key)
            stage = get_stage(stage_num)
            print(f"✅ Stage {stage_num} ({stage.stage_name}) created")
        
        print("✅ All stages created successfully")
        return True
        
    except Exception as e:
        print(f"❌ Agent creation test failed: {e}")
        traceback.print_exc()
        return False

async def main():
    """Main test function"""
    print("🚀 Starting debug tests...\n")
    
    # Test imports
    if not test_imports():
        print("❌ Import tests failed")
        return
    
    # Test config
    if not test_config():
        print("❌ Config tests failed")
        return
    
    # Test agent creation
    if not await test_agent_creation():
        print("❌ Agent creation tests failed")
        return
    
    print("\n🎉 All tests passed! The system should work now.")
    print("\n💡 Try running: python demo/demo_runner.py")

if __name__ == "__main__":
    asyncio.run(main())
