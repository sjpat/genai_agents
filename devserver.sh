#!/bin/sh
export PYTHONPATH=$PYTHONPATH:.
export MODEL_NAME="gemini-2.0-flash-lite-001"
source .venv/bin/activate
# python -u -m flask --app main run --debug
mlflow server --host 127.0.0.1 --port 8080 &
python mcp_server/prediction_server.py &
python mcp_server/web_server.py &
python mcp_server/reddit_server.py &
python mcp_server/balldontlie_server.py &
wait