import asyncio
import sys
import os
sys.path.append(os.getcwd())
from mcp.server.fastmcp import FastMCP
from src.util.logger import get_logger

logger = get_logger("WebServer")

mcp = FastMCP("Web Server", port=8002)

@mcp.tool()
async def news_api(query: str) -> dict:
    """
    Gets the latest news for a given query.
    """
    logger.info(f"Getting news for '{query}'")
    # TODO: Implement actual news api logic
    return {
        "status": "success",
        "query": query,
        "articles": [
            {"title": f"Mock news article about {query}", "source": "Mock Sports News", "url": "https://mock.sports.news/article1"},
            {"title": f"Another mock article about {query}", "source": "Mock News", "url": "https://mock.news/article2"},
        ]
    }

if __name__ == "__main__":
    mcp.run(transport="stdio")
