from langgraph.graph import StateGraph, END
from src.agents.state import AgentState
from src.agents.research_agent import ResearchAgent

# Initialize the agent
agent = ResearchAgent()

# Define the graph
builder = StateGraph(AgentState)

# Define the nodes
builder.add_node("research", agent.research)
builder.add_node("tools", agent.run_tools)

# Define the edges
builder.set_entry_point("research")
builder.add_conditional_edges("research", agent.should_continue, {"continue": "tools", "end": END})
builder.add_edge("tools", "research")

# Compile the graph
graph = builder.compile()