"""Train the churn model, evaluate it on the test set and save it for the API."""

import os

# Must be set before numpy is imported (see OpenBLAS issue on Windows)
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import joblib
import mlflow
from sklearn.metrics import average_precision_score, roc_auc_score

from churn.config import (
    EXPERIMENT_NAME,
    MLFLOW_ARTIFACTS_DIR,
    MLFLOW_TRACKING_URI,
    MODEL_PATH,
    MODELS_DIR,
)
from churn.data import load_features, split_data
from churn.model import XGB_PARAMS, build_model


def main() -> None:
    X_train, X_test, y_train, y_test = split_data(load_features())

    model = build_model().fit(X_train, y_train)

    proba = model.predict_proba(X_test)[:, 1]
    metrics = {
        "roc_auc": roc_auc_score(y_test, proba),
        "pr_auc": average_precision_score(y_test, proba),
    }

    MODELS_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    if mlflow.get_experiment_by_name(EXPERIMENT_NAME) is None:
        mlflow.create_experiment(EXPERIMENT_NAME, artifact_location=MLFLOW_ARTIFACTS_DIR.as_uri())
    mlflow.set_experiment(EXPERIMENT_NAME)

    with mlflow.start_run(run_name="train_script"):
        mlflow.set_tag("model_type", "xgboost")
        mlflow.log_params(XGB_PARAMS)
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(MODEL_PATH))

    print(f"Model saved to {MODEL_PATH}")
    for name, value in metrics.items():
        print(f"  {name}: {value:.3f}")


if __name__ == "__main__":
    main()