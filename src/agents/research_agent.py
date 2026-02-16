import json
from typing import Dict, List, Any
from dataclasses import dataclass
from datetime import datetime
from pydantic import BaseModel
from enum import Enum

from mcp_adapters.client import create_mcp_client
from util.logger import get_logger
from transformers import pipeline
from config import HUGGINGFACE_CONFIG

from core.invoke_model import invoke_model_with_tools
from agents.state import AgentState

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
        self.available_tools = [
            {
                "type": "function",
                "function": {
                    "name": "predict_over_under",
                    "description": "Predict the over/under for a given NBA matchup.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "input_data": {
                                "type": "array",
                                "description": "List of dictionaries where each row contains the features of a game",
                            }
                        },
                        "required": ["input_data"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_model_metadata",
                    "description": "Get metadata about the currently loaded NBA model.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_input_schema",
                    "description": "Get the input schema for the prediction model.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_key_features",
                    "description": "Get the key features from the prediction model.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "reddit_scraper",
                    "description": "Scrapes a subreddit for a given query.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "subreddit": {
                                "type": "string",
                                "description": "The subreddit to scrape"
                            },
                            "query": {
                                "type": "string",
                                "description": "The query to search for"
                            }
                        },
                        "required": ["subreddit", "query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "news_api",
                    "description": "Gets the latest news for a given query.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The query to search for"
                            }
                        },
                        "required": ["query"]
                    }
                }
            }
        ]

        logger.info("ResearchAgent initialized with available tools.")
    
    @classmethod
    async def create(cls) -> "ResearchAgent":
        agent = cls()
        await agent._initialize_mcp_connection()
        agent.is_initialized = True
        return agent
    
    async def _initialize_mcp_connection(self):
        servers_to_connect = ["prediction_server", "web_server"]
        for server_name in servers_to_connect:
            try:
                client = create_mcp_client()
                await client._initialize_client(server_name)
                self.clients[server_name] = client
                for tool in client.available_tools:
                    self.tool_to_server[tool['name']] = server_name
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
