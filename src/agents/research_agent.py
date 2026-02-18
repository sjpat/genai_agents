from dotenv import load_dotenv
import os

load_dotenv(dotenv_path=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '.env')))
import json
import sys
sys.path.append(os.getcwd())
from typing import Dict, List, Any
from dataclasses import dataclass
from datetime import datetime
from pydantic import BaseModel
from enum import Enum

from src.mcp_adapters.client import create_mcp_client
from src.util.logger import get_logger
from config import HUGGINGFACE_CONFIG

from src.core.invoke_model import invoke_model_with_tools
from src.agents.state import AgentState

logger = get_logger(__name__)

class ResearchAgent:
    """
    Agent that performs ReAct loops to research a given matchup
    """

    def __init__(self):
        self.clients = {}
        self.tool_to_server = {}
        self.max_iterations = 5
        self.is_initialized = False
        self.available_tools = []

        logger.info("ResearchAgent initialized with available tools.")
    
    @classmethod
    async def create(cls) -> "ResearchAgent":
        agent = cls()
        await agent._initialize_mcp_connection()
        agent.is_initialized = True
        return agent
    
    async def _initialize_mcp_connection(self):
        servers_to_connect = ["prediction_server", "web_server", "tavily-api"]
        for server_name in servers_to_connect:
            try:
                client = create_mcp_client()
                await client._initialize_client(server_name)
                self.clients[server_name] = client
                for tool in client.available_tools:
                    self.tool_to_server[tool['name']] = server_name
                    self.available_tools.append(
                        {
                            "type": "function",
                            "function": {
                                "name": tool['name'],
                                "description": tool['description'],

                                "parameters": tool['input_schema']
                            }
                        }
                    )

                logger.info(f"Successfully connected to {server_name} and discovered tools.")
            except Exception as e:
                logger.error(f"Failed to connect with mcp client for server {server_name}: {e}")
    
    async def research(self, state: AgentState) -> AgentState:
        logger.info(f"Starting research for query: {state['task']}")

        # Invoke the model with the current state
        response = invoke_model_with_tools(state['messages'], self.available_tools)

        # Append the response to the messages
        state['messages'].append(response)

        return state

    async def run_tools(self, state: AgentState) -> AgentState:
        # Get the last message which should be a tool call
        last_message = state['messages'][-1]

        if "tool_calls" not in last_message:
            return state

        for tool_call in last_message["tool_calls"]:
            tool_name = tool_call['function']['name']
            tool_input = tool_call['function']['arguments']
            
            logger.info(f"Running tool {tool_name} with input {tool_input}")

            server_name = self.tool_to_server.get(tool_name)
            if server_name:
                client = self.clients.get(server_name)
                if client:
                    result = await client.call_tool(tool_name, tool_input)
                else:
                    result = {"message": f"MCP client for server {server_name} not found."}
            else:
                result = {"message": f"Tool {tool_name} not found in any MCP server."}

            state['messages'].append({"role": "tool", "name": tool_name, "content": json.dumps(result)})

        return state

    def should_continue(self, state: AgentState) -> str:
        # If there are tool calls, then we should continue
        if "tool_calls" in state['messages'][-1]:
            return "continue"
        else:
            return "end"

async def research_node(state: AgentState) -> AgentState:
    agent = await ResearchAgent.create()
    return await agent.research(state)

async def run_tools_node(state: AgentState) -> AgentState:
    agent = await ResearchAgent.create()
    return await agent.run_tools(state)

if __name__ == '__main__':
    import asyncio
    from langgraph.graph import StateGraph, END
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.errors import GraphRecursionError

    # Define the graph
    graph = StateGraph(AgentState)
    graph.add_node("research", research_node)
    graph.add_node("run_tools", run_tools_node)

    # Define the edges
    graph.set_entry_point("research")
    graph.add_conditional_edges(
        "research",
        lambda state: "run_tools" if "tool_calls" in state['messages'][-1] else END,
        {"run_tools": "run_tools", END: END}
    )
    graph.add_edge("run_tools", "research")


    # Compile the graph
    app = graph.compile(checkpointer=MemorySaver())

    # Define the inputs
    inputs = {"messages": [{"role": "user", "content": "Will the hawks 76ers game go over 220 points?"}], "task": "Research the matchup between the Hawks and 76ers and determine if the game will go over 220 points."}
    config = {"configurable": {"thread_id": "1"}}
    # Run the graph
    async def run_graph():
        async for event in app.astream_events(inputs, config=config, version="v1"):
            print(event)

    try:
        asyncio.run(run_graph())
    except GraphRecursionError:
        print("GraphRecursionError: The graph has reached the recursion limit.")
