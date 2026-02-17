import asyncio
import sys
import os
sys.path.append(os.getcwd())
from mcp.server.fastmcp import FastMCP
from src.util.logger import get_logger
import aiohttp

logger = get_logger("BallDontLieServer")

mcp = FastMCP("Ball Don't Lie Server", port=8004)

@mcp.tool()
async def get_player_news(player_name: str) -> dict:
    """
    Gets the latest news for a given player.
    """
    logger.info(f"Getting news for '{player_name}'")
    
    # First, search for the player to get their ID
    search_url = f"https://balldontlie.io/api/v1/players?search={player_name}"
    player_id = None
    
    async with aiohttp.ClientSession() as session:
        async with session.get(search_url) as response:
            if response.status == 200:
                data = await response.json()
                if data["data"]:
                    player_id = data["data"][0]["id"]
                else:
                    return {"status": "error", "message": f"Player '{player_name}' not found."}
            else:
                return {"status": "error", "message": "Failed to search for player."}

    # If we have a player ID, get their season averages
    if player_id:
        stats_url = f"https://www.balldontlie.io/api/v1/season_averages?player_ids[]={player_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(stats_url) as response:
                if response.status == 200:
                    stats_data = await response.json()
                    return {
                        "status": "success",
                        "player_name": player_name,
                        "stats": stats_data["data"]
                    }
                else:
                    return {"status": "error", "message": "Failed to get player stats."}
    
    return {"status": "error", "message": "An unknown error occurred."}

if __name__ == "__main__":
    mcp.run(transport="stdio")
