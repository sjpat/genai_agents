import os
import sys
sys.path.append(os.getcwd())
from typing import Any, List, Dict
from contextlib import asynccontextmanager

import mlflow.sklearn
import numpy as np
import polars as pl
import polars.selectors as cs
from mcp.server.fastmcp import FastMCP

from src.util.logger import get_logger

logger = get_logger("PredictionServer")

# --- CONFIGURATION ---
MLFLOW_TRACKING_URI = "http://localhost:8080"

# Central registry to hold loaded models in memory
model_registry = {}

# Configuration for models
MODEL_CONFIG = {
    "over_under": {
        "name": "nba_over_under",
        "version": "latest",
        "uri": "models:/nba_over_under/latest" 
    }
}

# --- LIFECYCLE MANAGEMENT ---
@asynccontextmanager
async def lifespan(server: FastMCP):
    """
    Loads the MLflow model into memory when the server starts.
    Prevents reloading the heavy model on every single API call.
    """
    print("Server starting... Connecting to MLflow...")
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    
    try:
        # Load Over/Under Model
        print(f"Loading model: {MODEL_CONFIG['over_under']['name']}...")
        model_uri = MODEL_CONFIG['over_under']['uri']
        
        # Load model into the global registry
        model_registry["over_under"] = mlflow.sklearn.load_model(model_uri)
        
        # Optional: Load metadata if available in the model object
        # model_registry["over_under_meta"] = mlflow.get_run(...) 
        
        print("✅ Model loaded successfully.")
    except Exception as e:
        print(f"❌ Failed to load model: {e}")
        # We don't raise here so the server can still start, 
        # but tools will fail if they try to access the model.
    
    yield
    
    print("Server shutting down... Cleaning up resources.")
    model_registry.clear()


# --- SERVER INITIALIZATION ---
mcp = FastMCP("NBA Prediction Server", lifespan=lifespan, port=8001)


# --- TOOLS ---

@mcp.tool()
async def predict_over_under(input_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Predicts the Over/Under outcome for NBA games.

    Args:
        input_data: A list of dictionaries, where each dict is a row of game features.
                    Example: [{"GP": 82, "W": 50, ...}]
    """
    model = model_registry.get("over_under")
    if not model:
        return {"error": "Model not loaded. Check server logs."}

    # 1. Convert Input to Polars DataFrame
    try:
        df = pl.DataFrame(input_data)
    except Exception as e:
        return {"error": f"Invalid data format: {str(e)}"}

    # 2. Preprocessing
    # Note: We use strict=False so it doesn't crash if columns are already missing
    df = df.drop(cs.ends_with("1"), strict=False)
    
    cols_to_drop = [
        "W_RANK", "L_RANK", "W_PCT_RANK", "FG_PCT_RANK", "FG3_PCT_RANK", 
        "PLUS_MINUS_RANK", "FTM_RANK", "FTA_RANK", "OREB_RANK", 
        "DREB_RANK", "REB_RANK", "STL_RANK", "BLK_RANK", "Score"
    ]
    
    # IMPORTANT: Removed "Score", "OU", "PTS" from this list.
    # We cannot log-transform the target variable during inference because it doesn't exist yet!
    # columns_to_log = [
    #     "GP", "W", "L", "W_PCT", "MIN", "FGM", "FGA", "FG_PCT", "FG3M", 
    #     "FG3A", "FG3_PCT", "FTM", "FTA", "FT_PCT", "OREB", "DREB", "REB", 
    #     "AST", "TOV", "STL", "BLK", "BLKA", "PF", "PFD", "PLUS_MINUS", 
    #     "GP_RANK", "MIN_RANK", "FGM_RANK", "FGA_RANK", "FG3M_RANK", 
    #     "FG3A_RANK", "TOV_RANK", "FT_PCT_RANK", "AST_RANK", "BLKA_RANK", 
    #     "PF_RANK", "PFD_RANK", "PTS_RANK"
    # ]

    # Drop unnecessary columns
    df = df.drop(cols_to_drop, strict=False)

    # Apply Log Transformation only to columns that exist in input
    # existing_log_cols = [c for c in columns_to_log if c in df.columns]
    
    # df_transformed = df.with_columns(
    #     (pl.col(existing_log_cols).log1p()).name.suffix("_log")
    # ).drop(existing_log_cols)
    df_transformed = df  # No log transformation during inference

    # 3. Create Dummy Variables (One-Hot Encoding)
    # WARNING: This is risky in production. If the input single row is missing a category 
    # that the model saw during training, the feature shape will mismatch.
    # TODO: sklearn Pipeline or MLflow signature.
    X = df_transformed.to_dummies()

    # 4. Align Columns with Model
    # If the model expects specific columns that to_dummies didn't create, we must add them as 0
    if hasattr(model, "feature_names_in_"):
        required_features = model.feature_names_in_
        
        # Add missing columns as 0
        for feature in required_features:
            if feature not in X.columns:
                X = X.with_columns(pl.lit(0).alias(feature))
        
        # Ensure order matches
        X = X.select(required_features)

    # 5. Predict
    # Convert Polars to Numpy/Pandas for Scikit-Learn/XGBoost compatibility
    X_numpy = X.to_numpy()
    
    predictions = model.predict(X_numpy)
    readable_labels = ["Over" if p == 1 else "Under" for p in predictions]
    
    # TODO: Add probabilities and confidence to output
    # 6. Get Probabilities (Safely)
    # confidence_scores = []
    
    # if hasattr(model, "predict_proba"):
    #     try:
    #         # Returns array of shape (n_samples, 2)
    #         probs = model.predict_proba(X_numpy) 
    #         # Extract probability of Class 1 (Over)
    #         confidence_scores = [round(p[1], 4) for p in probs]
    #     except Exception as e:
    #         print(f"Warning: Could not calculate probabilities: {e}")
    #         confidence_scores = [None] * len(predictions)
    # else:
    #     # Fallback if model doesn't support probabilities
    #     confidence_scores = ["N/A"] * len(predictions)

    # # 3. Combine into a structured response
    # results = []
    # for pred, conf in zip(predictions, confidence_scores):
    #     label = "Over" if pred == 1 else "Under"
        
    #     # Create a clear sentence or object for the LLM
    #     results.append({
    #         "outcome": label,
    #         "confidence": conf, 
    #         "note": "High confidence" if (conf is not None and (conf > 0.7 or conf < 0.3)) else "Uncertain"
    #     })

    return {
            "status": "success",
            "record_count": len(predictions),
            "raw_predictions": predictions.tolist(),   # Keep the raw data for math
            "human_readable": readable_labels,         # Give the LLM the answer directly
            "key": { 0: "Under", 1: "Over" }           # Explicit legend for clarity
        }

@mcp.tool()
async def get_model_metadata() -> dict:
    """
    Get metadata about the currently loaded NBA model.
    """
    model = model_registry.get("over_under")
    
    if not model:
        return {"status": "Model not loaded"}

    # Try to extract real metadata if available in the XGBoost/Sklearn object
    meta = {
        "model_name": MODEL_CONFIG["over_under"]["name"],
        "server_uri": MODEL_CONFIG["over_under"]["uri"],
        "type": type(model).__name__,
        "input_features_count": getattr(model, "n_features_in_", "Unknown"),
        "classes": getattr(model, "classes_", "Unknown").tolist() if hasattr(model, "classes_") else "Regression/Binary"
    }
    
    return meta

@mcp.tool()
async def get_input_schema() -> dict:
    """
    Returns the required input structure for the prediction model.
    Call this tool first to ensure you have the correct data fields.
    """
    return {
        "description": "Input data for NBA Over/Under prediction.",
        "data_structure": "List[Dict[str, Any]] - A list of game records.",
        "required_numeric_fields": [
            "GP", "W", "L", "W_PCT", "MIN", "FGM", "FGA", "FG_PCT", 
            "FG3M", "FG3A", "FG3_PCT", "FTM", "FTA", "FT_PCT", "OREB", 
            "DREB", "REB", "AST", "TOV", "STL", "BLK", "BLKA", "PF", 
            "PFD", "PLUS_MINUS"
        ],
        "required_categorical_fields": [
            # Add any fields that become dummy variables here, e.g.:
            # "TEAM_ID", "MATCHUP", "HOME_AWAY"
        ],
        "notes": "Do NOT include 'Score' or 'OU' fields, as those are the targets."
    }

@mcp.tool()
async def get_key_features() -> dict:
    """
    Returns the top 10 most important features driving the model's predictions.
    Useful for explaining 'why' the model favors a specific outcome.
    """
    model = model_registry.get("over_under")
    if not model:
        return {"error": "Model not loaded"}

    # 1. Attempt to get feature importances (Works for XGBoost/RandomForest)
    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
    # 2. Fallback for Linear Models (Logistic Regression, etc.)
    elif hasattr(model, "coef_"):
        importances = np.abs(model.coef_[0])
    else:
        return {"error": "This model type does not support feature importance extraction."}

    # 3. Attempt to get feature names
    # Sklearn/XGBoost models usually store this after fitting
    if hasattr(model, "feature_names_in_"):
        feature_names = model.feature_names_in_
    else:
        # Fallback if names are lost: create generic indices
        feature_names = [f"feature_{i}" for i in range(len(importances))]

    # 4. Combine, Sort, and Return Top 10
    # Zip names with scores
    features_list = list(zip(feature_names, importances))
    
    # Sort by importance (descending)
    features_list.sort(key=lambda x: x[1], reverse=True)
    
    # Format for JSON response
    top_features = {
        name: float(score) 
        for name, score in features_list[:10]
    }

    return {
        "status": "success", 
        "top_features": top_features
    }

if __name__ == "__main__":
    mcp.run(transport="stdio")