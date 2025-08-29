"""
Simplified LangGraph Implementation for Demo
This is a basic implementation to demonstrate the workflow concept
In a real implementation, you would use the actual LangGraph library
"""

from typing import Dict, Any, Callable, Optional, List
from dataclasses import dataclass
import asyncio


@dataclass
class StateGraph:
    """Simplified state graph implementation"""
    
    def __init__(self, state_class):
        self.state_class = state_class
        self.nodes = {}
        self.edges = {}
        self.conditional_edges = {}
        self.entry_point = None
        self.checkpointer = None
    
    def add_node(self, name: str, func: Callable):
        """Add a node to the graph"""
        self.nodes[name] = func
    
    def add_edge(self, from_node: str, to_node: str):
        """Add an edge between nodes"""
        if from_node not in self.edges:
            self.edges[from_node] = []
        self.edges[from_node].append(to_node)
    
    def add_conditional_edges(self, from_node: str, condition_func: Callable):
        """Add conditional edges"""
        self.conditional_edges[from_node] = condition_func
    
    def set_entry_point(self, node_name: str):
        """Set the entry point of the graph"""
        self.entry_point = node_name
    
    def compile(self, checkpointer=None):
        """Compile the graph"""
        self.checkpointer = checkpointer
        return CompiledGraph(self)


class CompiledGraph:
    """Compiled graph that can be executed"""
    
    def __init__(self, graph: StateGraph):
        self.graph = graph
    
    async def astream(self, initial_state, config=None):
        """Execute the graph asynchronously"""
        current_state = initial_state
        current_node = self.graph.entry_point
        
        while current_node and current_node != "END":
            # Execute current node
            if current_node in self.graph.nodes:
                node_func = self.graph.nodes[current_node]
                
                try:
                    # Execute the node function
                    current_state = await node_func(current_state)
                    
                    # Yield the result
                    yield {current_node: current_state}
                    
                    # Determine next node
                    next_node = self._get_next_node(current_node, current_state)
                    current_node = next_node
                    
                except Exception as e:
                    print(f"Error executing node {current_node}: {e}")
                    break
            else:
                print(f"Unknown node: {current_node}")
                break
        
        # Final yield
        yield {"__end__": current_state}
    
    def _get_next_node(self, current_node: str, state) -> Optional[str]:
        """Determine the next node to execute"""
        
        # Check conditional edges first
        if current_node in self.graph.conditional_edges:
            condition_func = self.graph.conditional_edges[current_node]
            return condition_func(state)
        
        # Check regular edges
        if current_node in self.graph.edges:
            edges = self.graph.edges[current_node]
            if edges:
                return edges[0]  # Take first edge
        
        # No more nodes
        return "END"


class MemorySaver:
    """Simple memory saver for checkpointing"""
    
    def __init__(self):
        self.memory = {}
    
    def save(self, thread_id: str, state: Any):
        """Save state to memory"""
        self.memory[thread_id] = state
    
    def load(self, thread_id: str) -> Any:
        """Load state from memory"""
        return self.memory.get(thread_id)


# Constants
END = "END"
