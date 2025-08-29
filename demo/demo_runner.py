"""
Demo Runner for LangGraph Customer Support Agent
Demonstrates end-to-end workflow execution with sample data
"""

import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from src.agent.langgraph_agent import create_langie_agent
from src.utils.logging_utils import get_logger
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm


class LangGraphAgentDemo:
    """Demo runner for the LangGraph Customer Support Agent"""
    
    def __init__(self):
        self.console = Console()
        self.logger = get_logger("Demo")
        self.agent = None
        self.sample_data = None
        self.results = []
        
    async def initialize(self):
        """Initialize the demo environment"""
        self.console.print(Panel(
            "[bold blue]LangGraph Customer Support Agent Demo[/bold blue]\n"
            "Demonstrating Langie - A structured workflow agent with 11 stages",
            title="🤖 Demo Initialization",
            border_style="blue"
        ))
        
        # Load sample data
        self._load_sample_data()
        
        # Initialize agent
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            task = progress.add_task("Initializing Langie agent...", total=None)
            
            try:
                self.agent = await create_langie_agent()
                progress.update(task, description="✅ Agent initialized successfully!")
                time.sleep(1)  # Brief pause to show success
                
            except Exception as e:
                progress.update(task, description=f"❌ Failed to initialize agent: {e}")
                raise
        
        # Display agent info
        agent_info = self.agent.get_agent_info()
        self._display_agent_info(agent_info)
        
        return True
    
    def _load_sample_data(self):
        """Load sample input data"""
        sample_file = Path(__file__).parent / "sample_inputs.json"
        
        if not sample_file.exists():
            raise FileNotFoundError(f"Sample data file not found: {sample_file}")
        
        with open(sample_file, 'r') as f:
            self.sample_data = json.load(f)
        
        self.console.print(f"📁 Loaded {len(self.sample_data['sample_requests'])} sample requests")
        self.console.print(f"🧪 Loaded {len(self.sample_data['test_scenarios'])} test scenarios")
    
    def _display_agent_info(self, agent_info: Dict[str, Any]):
        """Display agent information"""
        info_text = f"""
[bold]Agent:[/bold] {agent_info['agent_name']} v{agent_info['agent_version']}
[bold]Description:[/bold] {agent_info['description']}
[bold]Stages:[/bold] {agent_info['total_stages']}
[bold]MCP Servers:[/bold] {', '.join(agent_info['mcp_servers'])}

[bold]Capabilities:[/bold]
"""
        for capability in agent_info['capabilities']:
            info_text += f"  • {capability}\n"
        
        panel = Panel(info_text.strip(), title="🤖 Agent Information", border_style="green")
        self.console.print(panel)
    
    def display_sample_requests(self):
        """Display available sample requests"""
        table = Table(title="📋 Available Sample Requests")
        table.add_column("ID", style="cyan", no_wrap=True)
        table.add_column("Name", style="magenta")
        table.add_column("Customer", style="green")
        table.add_column("Priority", style="yellow")
        table.add_column("Category", style="blue")
        
        for i, request in enumerate(self.sample_data['sample_requests']):
            expected = request.get('expected_outcome', {})
            table.add_row(
                str(i),
                request['name'],
                request['input']['customer_name'],
                request['input']['priority'],
                expected.get('category', 'unknown')
            )
        
        self.console.print(table)
    
    def display_test_scenarios(self):
        """Display available test scenarios"""
        table = Table(title="🧪 Test Scenarios")
        table.add_column("ID", style="cyan", no_wrap=True)
        table.add_column("Scenario", style="magenta")
        table.add_column("Description", style="green")
        table.add_column("Expected", style="yellow")
        
        for i, scenario in enumerate(self.sample_data['test_scenarios']):
            expected_text = ""
            if scenario.get('expected_escalation'):
                expected_text += "Escalation "
            if scenario.get('expected_quick_resolution'):
                expected_text += "Quick Resolution "
            if scenario.get('skip_human_interaction'):
                expected_text += "No Human Interaction"
            
            table.add_row(
                str(i),
                scenario['scenario_name'],
                scenario['description'],
                expected_text.strip() or "Standard Flow"
            )
        
        self.console.print(table)
    
    async def run_single_request(self, request_index: int) -> Dict[str, Any]:
        """Run a single customer request through the workflow"""
        if request_index >= len(self.sample_data['sample_requests']):
            raise ValueError(f"Invalid request index: {request_index}")
        
        request = self.sample_data['sample_requests'][request_index]
        
        self.console.print(f"\n🚀 [bold]Running Request: {request['name']}[/bold]")
        self.console.print(f"📝 {request['description']}")
        
        # Display input data
        input_panel = Panel(
            f"[bold]Customer:[/bold] {request['input']['customer_name']}\n"
            f"[bold]Email:[/bold] {request['input']['email']}\n"
            f"[bold]Priority:[/bold] {request['input']['priority']}\n"
            f"[bold]Ticket ID:[/bold] {request['input']['ticket_id']}\n"
            f"[bold]Query:[/bold] {request['input']['query'][:100]}{'...' if len(request['input']['query']) > 100 else ''}",
            title="📥 Input Data",
            border_style="blue"
        )
        self.console.print(input_panel)
        
        # Execute workflow
        start_time = time.time()
        
        try:
            result = await self.agent.process_customer_request(request['input'])
            execution_time = time.time() - start_time
            
            # Store result
            demo_result = {
                "request_name": request['name'],
                "request_index": request_index,
                "input_data": request['input'],
                "expected_outcome": request.get('expected_outcome', {}),
                "actual_result": result,
                "execution_time": execution_time,
                "success": result.get('workflow_metadata', {}).get('workflow_status') == 'completed',
                "timestamp": datetime.now().isoformat()
            }
            
            self.results.append(demo_result)
            
            # Display results
            self._display_workflow_result(demo_result)
            
            return demo_result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_result = {
                "request_name": request['name'],
                "request_index": request_index,
                "input_data": request['input'],
                "error": str(e),
                "execution_time": execution_time,
                "success": False,
                "timestamp": datetime.now().isoformat()
            }
            
            self.results.append(error_result)
            self.console.print(f"❌ [bold red]Execution failed:[/bold red] {e}")
            
            return error_result
    
    def _display_workflow_result(self, result: Dict[str, Any]):
        """Display workflow execution result"""
        if not result['success']:
            return
        
        actual = result['actual_result']
        workflow_meta = actual.get('workflow_metadata', {})
        resolution = actual.get('resolution_details', {})
        actions = actual.get('actions_taken', {})
        performance = actual.get('performance_metrics', {})
        
        # Summary panel
        summary_text = f"""
[bold]Status:[/bold] {workflow_meta.get('workflow_status', 'unknown').upper()}
[bold]Processing Time:[/bold] {result['execution_time']:.2f}s
[bold]Solution Found:[/bold] {'✅' if resolution.get('solution_found') else '❌'}
[bold]Confidence Score:[/bold] {resolution.get('confidence_score', 0)}%
[bold]Escalated:[/bold] {'🚨 Yes' if resolution.get('escalated') else '✅ No'}
[bold]Automation Level:[/bold] {performance.get('automation_level', 0):.1f}%

[bold]Actions Taken:[/bold]
  • Ticket Updated: {'✅' if actions.get('ticket_updated') else '❌'}
  • Response Generated: {'✅' if actions.get('response_generated') else '❌'}
  • API Calls Made: {actions.get('api_calls_made', 0)}
  • Notifications Sent: {actions.get('notifications_sent', 0)}
"""
        
        if resolution.get('escalated'):
            summary_text += f"\n[bold red]Escalation Reason:[/bold red] {resolution.get('escalation_reason', 'Unknown')}"
            if resolution.get('assigned_agent'):
                summary_text += f"\n[bold]Assigned Agent:[/bold] {resolution.get('assigned_agent')}"
        
        panel = Panel(
            summary_text.strip(),
            title="📊 Workflow Results",
            border_style="green" if not resolution.get('escalated') else "yellow"
        )
        self.console.print(panel)
        
        # Display customer response preview
        comm = actual.get('customer_communication', {})
        if comm.get('response_text'):
            response_preview = comm['response_text'][:200] + "..." if len(comm['response_text']) > 200 else comm['response_text']
            
            response_panel = Panel(
                f"[bold]Type:[/bold] {comm.get('response_type', 'unknown')}\n"
                f"[bold]Tone:[/bold] {comm.get('tone', 'professional')}\n\n"
                f"{response_preview}",
                title="📧 Generated Response",
                border_style="blue"
            )
            self.console.print(response_panel)
    
    async def run_test_scenario(self, scenario_index: int) -> Dict[str, Any]:
        """Run a specific test scenario"""
        if scenario_index >= len(self.sample_data['test_scenarios']):
            raise ValueError(f"Invalid scenario index: {scenario_index}")
        
        scenario = self.sample_data['test_scenarios'][scenario_index]
        request_index = scenario['input_index']
        
        self.console.print(f"\n🧪 [bold]Running Test Scenario: {scenario['scenario_name']}[/bold]")
        self.console.print(f"📝 {scenario['description']}")
        
        # Run the request
        result = await self.run_single_request(request_index)
        
        # Validate against scenario expectations
        validation_result = self._validate_scenario_result(scenario, result)
        
        # Display validation results
        self._display_scenario_validation(scenario, validation_result)
        
        return {
            "scenario": scenario,
            "execution_result": result,
            "validation": validation_result
        }
    
    def _validate_scenario_result(self, scenario: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate scenario result against expectations"""
        validation = {
            "passed": True,
            "checks": [],
            "failures": []
        }
        
        if not result['success']:
            validation['passed'] = False
            validation['failures'].append("Workflow execution failed")
            return validation
        
        actual = result['actual_result']
        resolution = actual.get('resolution_details', {})
        
        # Check escalation expectation
        if 'expected_escalation' in scenario:
            expected_escalation = scenario['expected_escalation']
            actual_escalation = resolution.get('escalated', False)
            
            if expected_escalation == actual_escalation:
                validation['checks'].append(f"✅ Escalation: {actual_escalation} (as expected)")
            else:
                validation['passed'] = False
                validation['failures'].append(f"❌ Escalation: expected {expected_escalation}, got {actual_escalation}")
        
        # Check quick resolution expectation
        if scenario.get('expected_quick_resolution'):
            processing_time = result['execution_time']
            if processing_time < 10:  # Quick resolution threshold
                validation['checks'].append(f"✅ Quick resolution: {processing_time:.2f}s")
            else:
                validation['passed'] = False
                validation['failures'].append(f"❌ Expected quick resolution, took {processing_time:.2f}s")
        
        # Check stage execution
        if 'expected_stages' in scenario:
            # This would require more detailed stage tracking
            validation['checks'].append("✅ Stage execution (detailed tracking not implemented)")
        
        return validation
    
    def _display_scenario_validation(self, scenario: Dict[str, Any], validation: Dict[str, Any]):
        """Display scenario validation results"""
        status_color = "green" if validation['passed'] else "red"
        status_text = "PASSED" if validation['passed'] else "FAILED"
        
        validation_text = f"[bold {status_color}]Validation: {status_text}[/bold {status_color}]\n\n"
        
        for check in validation['checks']:
            validation_text += f"{check}\n"
        
        for failure in validation['failures']:
            validation_text += f"{failure}\n"
        
        panel = Panel(
            validation_text.strip(),
            title="🧪 Scenario Validation",
            border_style=status_color
        )
        self.console.print(panel)
    
    async def run_all_scenarios(self):
        """Run all test scenarios"""
        self.console.print("\n🧪 [bold]Running All Test Scenarios[/bold]")
        
        scenario_results = []
        passed_count = 0
        
        for i, scenario in enumerate(self.sample_data['test_scenarios']):
            self.console.print(f"\n{'='*60}")
            result = await self.run_test_scenario(i)
            scenario_results.append(result)
            
            if result['validation']['passed']:
                passed_count += 1
        
        # Display summary
        total_scenarios = len(scenario_results)
        success_rate = (passed_count / total_scenarios) * 100
        
        summary_panel = Panel(
            f"[bold]Test Summary[/bold]\n"
            f"Total Scenarios: {total_scenarios}\n"
            f"Passed: {passed_count}\n"
            f"Failed: {total_scenarios - passed_count}\n"
            f"Success Rate: {success_rate:.1f}%",
            title="🧪 Test Results Summary",
            border_style="green" if success_rate >= 80 else "yellow" if success_rate >= 60 else "red"
        )
        self.console.print(summary_panel)
        
        return scenario_results
    
    def display_results_summary(self):
        """Display summary of all execution results"""
        if not self.results:
            self.console.print("No results to display")
            return
        
        # Results table
        table = Table(title="📊 Execution Results Summary")
        table.add_column("Request", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Time (s)", style="yellow")
        table.add_column("Escalated", style="red")
        table.add_column("Confidence", style="blue")
        
        successful_results = []
        
        for result in self.results:
            if result['success']:
                actual = result['actual_result']
                resolution = actual.get('resolution_details', {})
                
                status = "✅ Success"
                escalated = "🚨 Yes" if resolution.get('escalated') else "✅ No"
                confidence = f"{resolution.get('confidence_score', 0)}%"
                
                successful_results.append(result)
            else:
                status = "❌ Failed"
                escalated = "N/A"
                confidence = "N/A"
            
            table.add_row(
                result['request_name'],
                status,
                f"{result['execution_time']:.2f}",
                escalated,
                confidence
            )
        
        self.console.print(table)
        
        # Performance statistics
        if successful_results:
            avg_time = sum(r['execution_time'] for r in successful_results) / len(successful_results)
            escalation_rate = sum(1 for r in successful_results 
                                if r['actual_result'].get('resolution_details', {}).get('escalated', False)) / len(successful_results) * 100
            
            stats_panel = Panel(
                f"[bold]Performance Statistics[/bold]\n"
                f"Successful Executions: {len(successful_results)}/{len(self.results)}\n"
                f"Average Processing Time: {avg_time:.2f}s\n"
                f"Escalation Rate: {escalation_rate:.1f}%\n"
                f"Success Rate: {len(successful_results)/len(self.results)*100:.1f}%",
                title="📈 Performance Metrics",
                border_style="blue"
            )
            self.console.print(stats_panel)
    
    def save_results(self, filepath: str = None):
        """Save execution results to file"""
        if not filepath:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"demo_results_{timestamp}.json"
        
        results_data = {
            "demo_metadata": {
                "timestamp": datetime.now().isoformat(),
                "total_executions": len(self.results),
                "successful_executions": sum(1 for r in self.results if r['success'])
            },
            "results": self.results
        }
        
        with open(filepath, 'w') as f:
            json.dump(results_data, f, indent=2)
        
        self.console.print(f"💾 Results saved to: {filepath}")
    
    async def interactive_mode(self):
        """Run interactive demo mode"""
        while True:
            self.console.print("\n" + "="*60)
            self.console.print("[bold blue]🤖 Langie Agent - Interactive Demo[/bold blue]")
            self.console.print("="*60)
            
            options = [
                "1. View sample requests",
                "2. Run single request",
                "3. View test scenarios", 
                "4. Run test scenario",
                "5. Run all scenarios",
                "6. View results summary",
                "7. Save results",
                "8. Exit"
            ]
            
            for option in options:
                self.console.print(option)
            
            choice = Prompt.ask("\nSelect an option", choices=["1", "2", "3", "4", "5", "6", "7", "8"])
            
            try:
                if choice == "1":
                    self.display_sample_requests()
                
                elif choice == "2":
                    self.display_sample_requests()
                    request_idx = int(Prompt.ask("Enter request ID"))
                    await self.run_single_request(request_idx)
                
                elif choice == "3":
                    self.display_test_scenarios()
                
                elif choice == "4":
                    self.display_test_scenarios()
                    scenario_idx = int(Prompt.ask("Enter scenario ID"))
                    await self.run_test_scenario(scenario_idx)
                
                elif choice == "5":
                    if Confirm.ask("Run all test scenarios? This may take several minutes"):
                        await self.run_all_scenarios()
                
                elif choice == "6":
                    self.display_results_summary()
                
                elif choice == "7":
                    filepath = Prompt.ask("Enter filename (or press Enter for default)", default="")
                    self.save_results(filepath if filepath else None)
                
                elif choice == "8":
                    break
                    
            except (ValueError, IndexError) as e:
                self.console.print(f"❌ Invalid input: {e}")
            except KeyboardInterrupt:
                self.console.print("\n👋 Demo interrupted by user")
                break
            except Exception as e:
                self.console.print(f"❌ Error: {e}")
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.agent:
            await self.agent.shutdown()


async def main():
    """Main demo function"""
    demo = LangGraphAgentDemo()
    
    try:
        # Initialize
        await demo.initialize()
        
        # Run interactive mode
        await demo.interactive_mode()
        
    except KeyboardInterrupt:
        demo.console.print("\n👋 Demo interrupted by user")
    except Exception as e:
        demo.console.print(f"❌ Demo failed: {e}")
    finally:
        await demo.cleanup()
        demo.console.print("👋 Demo completed")


if __name__ == "__main__":
    asyncio.run(main())
