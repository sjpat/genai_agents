import polars as pl
import polars.selectors as cs
import numpy as np

import mlflow 
from mlflow import MlflowClient
from mlflow.models import infer_signature
from hyperopt import fmin, tpe, hp, STATUS_OK, Trials
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, recall_score

from xgboost import XGBClassifier

def create_and_train_model(X_train, y_train, X_val, y_val, eta: float, max_depth: int, n_estimators: int, subsample: float):
    """
    Create and train a xgboost classifier with specified hyperparameters.

    Returns:
        dict: Training results including model and metrics
    """

    param = {
        'max_depth': max_depth,
        'eta': eta,
        'objective': 'multi:softprob',
        # 'num_class': num_class,
        'n_estimators': n_estimators,
        # 'max_leaves': max_leaves,
        "subsample": subsample,
    }   

    model = XGBClassifier(param, random_state=1, early_stopping_rounds=15)
    history = model.fit(X_train, y_train, eval_set=[(X_val, y_val)])
    pred = model.predict(X_val)

    val_loss = model.best_score
    recal_scores = recall_score(y_val, pred, average="weighted")
    accuracy_scores = accuracy_score(y_val, pred)

    return {
        "model": model,
        "recall": recal_scores,
        "accuracy": accuracy_scores,
        "val_loss": val_loss,
        "history": history
    }

def objective(params):
    """
    Objective function for hyperparameter optimization.
    This function will be called by Hyperopt for each trial.
    """
    with mlflow.start_run(nested=True):
        mlflow.log_params(
            {
                'max_depth': params["max_depth"],
                'eta': params["eta"],
                'objective': 'multi:softprob',
                # 'num_class': params["num_class"],
                "n_estimators": params["n_estimators"],
                "subsample": params["subsample"],
                # 'max_leaves': params["max_leaves"],
            }
        )
        print(params)
        result = create_and_train_model(
            X_train=X_train,
            y_train=y_train,
            X_val=X_val,
            y_val=y_val,
            max_depth=params["max_depth"],
            eta=params["eta"],
            # num_class=params["num_class"],
            n_estimators=params["n_estimators"],
            # max_leaves=params["max_leaves"],
            subsample=params["subsample"],
        )

        mlflow.log_metrics(
            {
                "accuracy": result["accuracy"],
                "recall": result["recall"],
                "val_loss": result["val_loss"]
            }
        )

        mlflow.sklearn.log_model(result["model"], name="model", signature=signature)
        # mlflow.sklearn.log_model(result["model"], name="model")



        return {"loss": result["val_loss"], "accuracy": result["accuracy"], "recall": result["recall"], "status": STATUS_OK}

search_space = {
    'max_depth': hp.uniformint("max_depth", 0, 20),
    'eta': hp.loguniform("eta", np.log(1e-5), np.log(1e-1)),
    # 'num_class': hp.uniformint("num_class", 0, 11),
    # 'max_leaves': hp.uniformint("max_leaves", 0, 11),
    "n_estimators": hp.uniformint("n_estimators", 100, 1000),
    "subsample": hp.uniform("subsample", 0.7, 1.0),
}

if __name__ == "__main__":
    dataset = "dataset_2012-23"
    con = "sqlite:////Users/shyamal/Documents/Workspace/genai_agents/src/data/dataset.sqlite"
    data = pl.read_database_uri(f"SELECT * FROM '{dataset}'", con)

    # data = data.drop(cs.ends_with("1"))

    cols_to_drop = ["W_RANK", "L_RANK", "W_PCT_RANK", "FG_PCT_RANK", "FG3_PCT_RANK", "PLUS_MINUS_RANK", "FTM_RANK", "FTA_RANK", "OREB_RANK", "DREB_RANK", "REB_RANK", "STL_RANK", "BLK_RANK", "Score"]
    # columns_to_log = ["GP", "W", "L", "W_PCT","MIN", "FGM", "FGA", "FG_PCT", "FG3M","FG3A", "FG3_PCT", "FTM", "FTA", "FT_PCT","OREB", "DREB", "REB", "AST", "TOV", "STL", "BLK", "BLKA", "PF", "PFD","PTS", "PLUS_MINUS", "GP_RANK", "MIN_RANK", "FGM_RANK", "FGA_RANK", "FG3M_RANK", "FG3A_RANK", "TOV_RANK", "FT_PCT_RANK", "AST_RANK","BLKA_RANK", "PF_RANK", "PFD_RANK", "PTS_RANK", "OU"]

    df = data.drop(cols_to_drop)

    # df_transformed = df.with_columns(
    #     (pl.col(columns_to_log).log1p()).name.suffix("_log")
    # )

    df_transformed = df

    client = MlflowClient(tracking_uri="http://127.0.0.1:8080")

    y = df_transformed['OU-Cover']
    X = df_transformed.drop(['OU-Cover'])

    X = X.to_dummies()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    X_train, X_val, y_train, y_val = train_test_split(X_train, y_train, test_size=0.2, random_state=42, stratify=y_train)

    signature = infer_signature(np.array(X_train), np.array(y_train))

    experiment_name = "NBA-predictions-OU-xgboost"
    mlflow.set_experiment(experiment_name)

    print("Starting hyperparameter optimization...")
    
    with mlflow.start_run(run_name="hyperparameter_sweep", nested=True):
        mlflow.log_params(
            {
                "optimization_method": "Tree-structured Parzen Estimator (TPE)",
                "max_evaluations": 15,
                "objective_metric": "validation_accuracy",
                "dataset": "nba_games",
                "model_type": "XGBoost",
            }
        )

        trials = Trials()
        best_params = fmin(
            fn=objective,
            space=search_space,
            algo=tpe.suggest,
            max_evals=15,
            trials=trials,
            verbose=True,
        )

        best_trial = min(trials.results, key=lambda x: x["loss"])
        # best_accuracy = best_trail["accuracy"]

        mlflow.log_params(
            {
                'best_max_depth': best_params["max_depth"],
                'best_eta': best_params["eta"],
                # 'best_num_class': best_params["num_class"],
                'best_n_estimators': best_params["n_estimators"],
                'best_subsample': best_params["subsample"],
                # 'best_max_leaves': best_params["max_leaves"],
            }
        )
        mlflow.log_metrics(
            {
                "bet_val_accuracy": best_trial["accuracy"],
                "best_val_recall": best_trial["recall"],
                "total_trials": len(trials.trials),
                "optimization_completed": 1,
            }
        )