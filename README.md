# LangGraph Customer Support Agent - "Langie"

A sophisticated customer support workflow agent built with LangGraph that orchestrates 11 stages of customer service automation through graph-based state management and MCP (Model Context Protocol) integration.

## 🎯 Overview

**Langie** is a structured and logical LangGraph Agent that models customer support workflows as graph-based stages. Each stage represents a step in the workflow, and the agent persists and passes state variables across stages while orchestrating abilities through MCP clients.

### Key Features

- 🧩 **Graph Orchestration**: 11-stage workflow with deterministic and non-deterministic execution
- 🔄 **State Persistence**: Comprehensive state management across all workflow stages
- 🌐 **MCP Integration**: Routes abilities to ATLAS (external) and COMMON (internal) servers
- 🤖 **Intelligent Decision Making**: Non-deterministic stage with solution evaluation and escalation logic
- 👤 **Human Interaction**: Built-in support for clarification requests and responses
- 📊 **Comprehensive Logging**: Structured logging with rich console output and performance metrics

## 🏗️ Architecture

### Workflow Stages

| Stage | Name | Mode | Description | MCP Server |
|-------|------|------|-------------|------------|
| 1 | INTAKE 📥 | Entry Point | Accept incoming request payload | - |
| 2 | UNDERSTAND 🧠 | Deterministic | Parse request text and extract entities | COMMON + ATLAS |
| 3 | PREPARE 🛠️ | Deterministic | Normalize fields, enrich records, add calculations | COMMON + ATLAS |
| 4 | ASK ❓ | Human Interaction | Request missing information | ATLAS |
| 5 | WAIT ⏳ | Deterministic | Capture and store human response | ATLAS |
| 6 | RETRIEVE 📚 | Deterministic | Search knowledge base and store data | ATLAS |
| 7 | DECIDE ⚖️ | Non-Deterministic | Evaluate solutions and make escalation decisions | COMMON + ATLAS |
| 8 | UPDATE 🔄 | Deterministic | Update and close tickets | ATLAS |
| 9 | CREATE ✍️ | Deterministic | Generate customer response | COMMON |
| 10 | DO 🏃 | Deterministic | Execute API calls and trigger notifications | ATLAS |
| 11 | COMPLETE ✅ | Output Point | Output final structured payload | - |

### MCP Server Architecture

- **ATLAS Server**: Handles external system interactions (knowledge base, CRM, notifications)
- **COMMON Server**: Handles internal processing (parsing, normalization, calculations)

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- pip package manager

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd analytos
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the demo**
   ```bash
   python demo/demo_runner.py
   ```

### Basic Usage

```python
import asyncio
from src.agent.langgraph_agent import create_langie_agent

async def main():
    # Initialize the agent
    agent = await create_langie_agent()
    
    # Process a customer request
    input_data = {
        "customer_name": "John Doe",
        "email": "john.doe@email.com",
        "query": "I forgot my password and can't login to my account",
        "priority": "high",
        "ticket_id": "TKT_2024_001"
    }
    
    # Execute the workflow
    result = await agent.process_customer_request(input_data)
    
    # Display results
    print(f"Workflow Status: {result['workflow_metadata']['workflow_status']}")
    print(f"Escalated: {result['resolution_details']['escalated']}")
    print(f"Confidence Score: {result['resolution_details']['confidence_score']}%")
    
    # Cleanup
    await agent.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
```

## 📁 Project Structure

```
analytos/
├── config/
│   ├── agent_config.yaml          # LangGraph agent configuration
│   └── abilities_mapping.json     # Stage-to-MCP server mapping
├── src/
│   ├── agent/
│   │   ├── langgraph_agent.py     # Main agent implementation
│   │   ├── state_manager.py       # State persistence logic
│   │   └── stage_definitions.py   # All 11 stage implementations
│   ├── mcp/
│   │   ├── atlas_server.py        # Mock ATLAS MCP server
│   │   ├── common_server.py       # Mock COMMON MCP server
│   │   └── mcp_client.py          # MCP client integration
│   └── utils/
│       └── logging_utils.py       # Structured logging utilities
├── demo/
│   ├── sample_inputs.json         # Test customer queries
│   └── demo_runner.py             # Interactive demonstration
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

## 🎮 Interactive Demo

The demo runner provides an interactive interface to test the agent:

```bash
python demo/demo_runner.py
```

### Demo Features

1. **View Sample Requests**: Browse pre-configured customer support scenarios
2. **Run Single Request**: Execute individual workflows with detailed logging
3. **Test Scenarios**: Run validation scenarios with expected outcomes
4. **Batch Testing**: Execute all scenarios with performance metrics
5. **Results Analysis**: View comprehensive execution summaries
6. **Export Results**: Save execution data for analysis

### Sample Scenarios

- **Password Reset**: Standard authentication issue (high confidence resolution)
- **Billing Dispute**: Negative sentiment requiring escalation
- **Product Defect**: Hardware issue with replacement workflow
- **General Inquiry**: Simple feature question (quick resolution)
- **Critical Issue**: Complex technical problem requiring immediate escalation

## 🔧 Configuration

### Agent Configuration (`config/agent_config.yaml`)

```yaml
agent:
  name: "Langie"
  description: "Structured and logical Lang Graph Agent for customer support workflows"
  version: "1.0.0"

stages:
  1:
    name: "INTAKE"
    mode: "entry_point"
    abilities: ["accept_payload"]
  # ... additional stages

mcp_servers:
  ATLAS:
    description: "External system interactions server"
    capabilities: ["external_api_calls", "knowledge_base_access"]
  COMMON:
    description: "Internal processing server"
    capabilities: ["text_processing", "data_normalization"]
```

### Abilities Mapping (`config/abilities_mapping.json`)

Defines the mapping between workflow abilities and MCP servers, including input/output schemas for each ability.

## 📊 State Management

The agent maintains comprehensive state across all workflow stages:

### Core State Fields

- **Customer Information**: Name, email, account details
- **Request Data**: Query, priority, ticket ID
- **Workflow Tracking**: Current stage, history, status
- **Stage Results**: Parsed data, entities, decisions, responses
- **Performance Metrics**: Processing time, MCP calls, automation level

### State Persistence

```python
from src.agent.state_manager import StateManager

# Initialize state manager
state_manager = StateManager()

# Create new workflow state
state = state_manager.initialize_state(input_data)

# Transition between stages
state_manager.transition_to_stage(2, {"stage_data": "example"})

# Complete stage with results
state_manager.complete_stage(2, {"success": True, "parsed_data": {...}})

# Export state for analysis
state_data = state_manager.export_state()
```

## 🌐 MCP Integration

### Server Capabilities

**ATLAS Server** (External Systems):
- Entity extraction from text
- Customer record enrichment
- Knowledge base search
- Escalation decision making
- Ticket management
- API execution
- Notification services

**COMMON Server** (Internal Processing):
- Request text parsing
- Field normalization
- Priority calculations
- Solution evaluation
- Response generation

### Custom MCP Servers

To integrate with real MCP servers, replace the mock implementations in `src/mcp/` with actual MCP client connections:

```python
from src.mcp.mcp_client import MCPConnectionManager

# Initialize with real MCP servers
mcp_manager = MCPConnectionManager()
await mcp_manager.initialize()

# Execute abilities
result = await mcp_manager.execute_ability("parse_request_text", raw_text="...")
```

## 📈 Performance Metrics

The agent tracks comprehensive performance metrics:

- **Processing Time**: Total workflow execution time
- **Stage Completion Rate**: Percentage of successfully completed stages
- **MCP Call Statistics**: Success rate, average duration, call distribution
- **Automation Level**: Percentage of automated vs. escalated resolutions
- **Escalation Rate**: Percentage of cases requiring human intervention

## 🧪 Testing & Validation

### Validation Criteria

- **Stage Completion**: All required outputs generated per stage
- **State Persistence**: Data correctly carried between stages
- **MCP Integration**: Abilities routed to correct servers
- **Decision Logic**: Non-deterministic stage makes appropriate choices
- **Performance Thresholds**: Processing time, confidence scores, automation levels

### Running Tests

```bash
# Run all test scenarios
python demo/demo_runner.py

# Select option 5: "Run all scenarios"
```

### Expected Outcomes

- **Success Rate**: >80% of scenarios should pass validation
- **Processing Time**: <30 seconds per workflow
- **Automation Level**: >70% for non-escalated cases
- **Confidence Scores**: >60% minimum for automated resolutions

## 🔍 Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed via `pip install -r requirements.txt`
2. **Configuration Errors**: Verify YAML syntax in `config/agent_config.yaml`
3. **MCP Connection Issues**: Check mock server initialization in MCP client
4. **State Management Errors**: Ensure proper stage transitions and data validation

### Debug Mode

Enable detailed logging by modifying the logging configuration:

```python
from src.utils.logging_utils import get_logger

logger = get_logger("Debug")
logger.logger.setLevel("DEBUG")
```

### Performance Optimization

- **Parallel MCP Calls**: Implement concurrent ability execution where possible
- **State Caching**: Cache frequently accessed state data
- **Stage Skipping**: Implement conditional stage execution based on request type

## 🤝 Contributing

### Development Setup

1. Fork the repository
2. Create a feature branch
3. Install development dependencies
4. Run tests to ensure functionality
5. Submit a pull request

### Code Style

- Follow PEP 8 Python style guidelines
- Use type hints for all function parameters and return values
- Include comprehensive docstrings for all classes and methods
- Maintain test coverage for new features

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **LangGraph**: For providing the graph-based workflow orchestration framework
- **Model Context Protocol (MCP)**: For enabling structured communication with external services
- **Rich**: For beautiful console output and interactive interfaces
- **Pydantic**: For robust data validation and serialization

## 📞 Support

For questions, issues, or contributions:

1. **Issues**: Create a GitHub issue with detailed description
2. **Discussions**: Use GitHub Discussions for general questions
3. **Documentation**: Refer to inline code documentation and examples

---

**Langie** - *A structured and logical Lang Graph Agent that thinks in stages, carries forward state variables, and orchestrates MCP clients to deliver intelligent customer support automation.*
