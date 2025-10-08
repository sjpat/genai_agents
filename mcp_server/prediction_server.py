from typing import Any
import mlflow.sklearn
import numpy as np

from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Over Under Prediction Model")

# Constants
MLFLOW_TRACKING_URI = "http://localhost:8080"
MODEL_NAME = "weather-app/1.0"
MODEL_VERSION = "1"
MODEL_URI = f"models:/{MODEL_NAME}/{MODEL_VERSION}"

@mcp.tool()
async def predict_over_under(features):
    """
    Use custom ML model to predict over/under.
    
    Args:
        features (dict): Input features for prediction.
    Returns:
        predictions: an array of predictions
    """
    model = mlflow.sklearn.load_model(MODEL_URI)
    predictions = model.predict([features])
    return np.array(predictions)

if __name__ == "__main__":
    mcp.run(transport="stdio")