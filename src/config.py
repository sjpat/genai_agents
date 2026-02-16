import os
import sys
from dotenv import load_dotenv

# Load environments variables from .env
load_dotenv()

HUGGINGFACE_CONFIG = {
    "api_key": os.getenv("HF_ACCESS_TOKEN", ""),
    "model_name": os.getenv("MODEL_ID", "google/gemma-3-270m-it"),
    "embed_model": os.getenv("EMBEDDING_MODEL_ID", "google/embeddinggemma-300m"),
    "use_gpu": False,
}

REDIS_CONFIG = {
    "redis_host": os.getenv("REDIS_HOST", "localhost"),
    "redis_port": int(os.getenv("REDIS_PORT", 6379)),
    "redis_db": int(os.getenv("REDIS_DB", 0))
}

CHROMA_CONFIG = {
    "chroma_persist_directory": os.getenv("CHROMA_PERSIST_DIRECTORY"),
    "chroma_port": int(os.getenv("CHROMA_PORT", 8000)),
    "chroma_host": os.getenv("CHROMA_HOST", "localhost"),
}

import sys

MCP_CONFIG = {
    "servers": {
        "prediction_server": {
            "command": sys.executable,
            "args": ["mcp_server/prediction_server.py"],
            "transport": "http",
            "url": "http://localhost:8001/mcp"
        },
        "web_server": {
            "command": sys.executable,
            "args": ["mcp_server/web_server.py"],
            "transport": "http",
            "url": "http://localhost:8002/mcp"
        },
        "balldontlie-api": {
            "url": "https://mcp.balldontlie.io/mcp",
            "transport": "http",
            "headers": {
                "Authorization": "<YOUR_BALLDONTLIE_API_KEY>"
                    }
            }
    },
    "default_server": "balldontlie-api",
    "connection_timeout": 30,
    "retry_attempts": 3,
}

DATA_DIRECTORY_CONFIG = {
    "path": os.getenv("DATA_DIRECTORY_PATH", "./data")
}
                                   