#!/bin/sh
source .venv/bin/activate
# python -u -m flask --app main run --debug
mlflow server --host 127.0.0.1 --port 8080