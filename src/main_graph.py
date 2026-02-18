from langgraph.graph import StateGraph, END
import sys
import os
sys.path.append(os.getcwd())
from src.agents.state import AgentState
from src.agents.research_agent import ResearchAgent
from src.agents.critic_agent import CriticAgent

class MainGraph:
    def __init__(self):
        self.research_agent = ResearchAgent()
        self.critic_agent = CriticAgent()

    def build_graph(self):
        # Define the graph
        builder = StateGraph(AgentState)

        # Define the nodes
        builder.add_node("research", self.research_agent.research)
        builder.add_node("critic", self.critic_agent.critique)

        # Define the edges
        builder.set_entry_point("research")
        builder.add_edge("research", "critic")
        builder.add_edge("critic", END)

        # Compile the graph
        return builder.compile()
