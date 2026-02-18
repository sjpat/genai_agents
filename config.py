import yaml
import sys
import os
sys.path.append(os.getcwd())

def load_config():
    with open('src/config/settings.yaml', 'r') as f:
        return yaml.safe_load(f)

MCP_CONFIG = load_config()
HUGGINGFACE_CONFIG = {"api_key": "your_api_key"}
