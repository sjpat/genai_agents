from typing import Dict, List, TypedDict, Annotated, Sequence, Any, Optional, Literal, Union
import json 
from langchain_core.messages import AIMessage, BaseMessage
from langgraph.graph import StateGraph, END
from generate.invoke_model import invoke_model

# Define the state type
class SimpleState(TypedDict):
    messages: List[BaseMessage]  # The conversation history
    next: str  # Where to go next in the graph
# Define a simple agent node
def simple_agent(state: SimpleState) -> SimpleState:
    """A simple agent that responds to the last message."""
    messages = state["messages"]
    response = invoke_model(messages)
    return {"messages": messages + [response], "next": "output"}
# Define an output node
def output(state: SimpleState):
    """Return the final state. This marks the end of the workflow."""
    return {"messages": state["messages"], "next": END}
# Build the graph
def build_simple_graph():
    """Build a simple LangGraph workflow."""
    # Create a new graph
    workflow = StateGraph(SimpleState)
    # Add nodes
    workflow.add_node("agent", simple_agent)
    workflow.add_node("output", output)
    # Add edges
    workflow.add_edge("agent", "output")
    # Set the entry point
    workflow.set_entry_point("agent")
    # Compile the graph
    return workflow.compile()