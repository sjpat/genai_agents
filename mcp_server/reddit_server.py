import asyncio
import sys
import os
sys.path.append(os.getcwd())
from mcp.server.fastmcp import FastMCP
from src.util.logger import get_logger
import aiohttp

logger = get_logger("RedditServer")

mcp = FastMCP("Reddit Server", port=8003)

@mcp.tool()
async def reddit_scraper(subreddit: str, query: str) -> dict:
    """
    Scrapes a subreddit for a given query.
    """
    logger.info(f"Scraping r/{subreddit} for '{query}'")
    url = f"https://www.reddit.com/r/{subreddit}/search.json?q={query}&restrict_sr=on"
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers={'User-agent': 'your bot 0.1'}) as response:
            if response.status == 200:
                data = await response.json()
                posts = []
                for post in data["data"]["children"]:
                    posts.append({
                        "title": post["data"]["title"],
                        "score": post["data"]["score"],
                        "url": post["data"]["url"]
                    })
                return {
                    "status": "success",
                    "subreddit": subreddit,
                    "query": query,
                    "posts": posts
                }
            else:
                return {
                    "status": "error",
                    "message": f"Failed to fetch data from Reddit: {response.status}"
                }

if __name__ == "__main__":
    mcp.run(transport="stdio")
