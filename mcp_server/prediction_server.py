from typing import Any
import mlflow.sklearn
import numpy as np
import polars as pl
import polars.selectors as cs
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Over Under Prediction Model")

# Constants
MLFLOW_TRACKING_URI = "http://localhost:8080"
MODEL_NAME = "nba_over_under"
MODEL_VERSION = "latest"
MODEL_URI = f"models:/{MODEL_NAME}/{MODEL_VERSION}"

@mcp.tool()
async def predict_over_under(iput_df: dict) -> Any:
    """
    Use custom ML model to predict over/under.
    
    Args:
        features (dict): Input features for prediction.
    Returns:
        predictions: an array of predictions
    """

    df = pl.DataFrame(iput_df)
    df = df.drop(cs.ends_with("1"))
    
    cols_to_drop = ["W_RANK", "L_RANK", "W_PCT_RANK", "FG_PCT_RANK", "FG3_PCT_RANK", "PLUS_MINUS_RANK", "FTM_RANK", "FTA_RANK", "OREB_RANK", "DREB_RANK", "REB_RANK", "STL_RANK", "BLK_RANK" ]
    columns_to_log = ["GP", "W", "L", "W_PCT","MIN", "FGM", "FGA", "FG_PCT", "FG3M","FG3A", "FG3_PCT", "FTM", "FTA", "FT_PCT","OREB", "DREB", "REB", "AST", "TOV", "STL", "BLK", "BLKA", "PF", "PFD","PTS", "PLUS_MINUS", "GP_RANK", "MIN_RANK", "FGM_RANK", "FGA_RANK", "FG3M_RANK", "FG3A_RANK", "TOV_RANK", "FT_PCT_RANK", "AST_RANK","BLKA_RANK", "PF_RANK", "PFD_RANK", "PTS_RANK", "Score", "OU"]

    df = df.drop(cols_to_drop)

    df_transformed = df.with_columns(
        (pl.col(columns_to_log).log1p()).name.suffix("_log")
    ).drop(columns_to_log)

    X = df_transformed.to_dummies()

    model = mlflow.sklearn.load_model(MODEL_URI)
    predictions = model.predict(X)
    return np.array(predictions)

if __name__ == "__main__":
    mcp.run(transport="stdio")