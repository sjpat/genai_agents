import aiohttp
import json
import asyncio
from typing import Dict, Any, Optional, List
from contextlib import AsyncExitStack
import sys 
from datetime import datetime
from src.util.logger import get_logger
from config import MCP_CONFIG

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client
logger = get_logger(__name__)

class MCPClient:

    def __init__(self):
        self.server_url = None
        self.transport = None
        self.session = None
        self.available_tools: List[Dict[str, Any]] = []
        self.tools_discovered = False
        self.exit_stack = AsyncExitStack()

    async def _initialize_client(self, server: str):
        if self.tools_discovered:
            return
        
        try:
            servers_config = MCP_CONFIG["servers"][server]
            self.server_url = servers_config["url"]
            self.transport = servers_config["transport"]

            logger.info(f"Initialzie MCP Web Client of {server} server and URL: {self.server_url}")

            # Discover tools
            if self.transport == "http":
                try:
                    async with streamablehttp_client(self.server_url) as (read, write, _):
                        async with ClientSession(read, write) as session:
                            await session.initialize()

                            response = await session.list_tools()
                            tools = response.tools

                            self.available_tools = [{
                                "name": tool.name,
                                "description": tool.description,
                                "input_schema": tool.inputSchema
                            } for tool in tools]

                            self.tools_discovered = True
                            logger.info(f"Discovered tools: {[tool.name for tool in tools]}")
                except Exception as e:
                    logger.error(f"Failed to connect to {self.server_url}: {e}")

            elif servers_config["transport"] == "stdio":
                server_params = StdioServerParameters(
                    command=servers_config["command"],
                    args=servers_config["args"],
                    env=None
                )

                stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
                self.stdio, self.write = stdio_transport
                self.session = await self.exit_stack.enter_async_context(ClientSession(self.stdio, self.write))
                
                await self.session.initialize()

                response = await self.session.list_tools()
                tools = response.tools

                self.available_tools = [{
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.inputSchema
                } for tool in tools]

                self.tools_discovered = True
                logger.info(f"Discovered tools: {[tool.name for tool in tools]}")
        except Exception as e:
            logger.error(f"Failed to discover tools: {e}")
            raise
    
    async def call_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        try:
            result = None
            if self.transport == "http":
                async with streamablehttp_client(self.server_url) as (read, write, _):
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        result = await session.call_tool(tool_name, arguments=parameters)
            elif self.transport == "stdio":
                if self.session:
                    result = await self.session.call_tool(tool_name, arguments=parameters)
                else:
                    return {"success": False, "error": "stdio session not initialized"}

            if result and hasattr(result, 'content') and result.content:
                content_text = result.content[0].text if result.content else ""
                try:
                    parsed_content = json.loads(content_text)
                    return parsed_content
                except json.JSONDecodeError:
                    return {"success": True, "result": content_text}
            else:
                return {"success": True, "result": "Tool returned no content."}

        except Exception as e:
            logger.error(f"Tool call failed: {e}")
            return {"success": False, "error": str(e)}
        
def create_mcp_client() -> MCPClient:
    return MCPClient()