from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from churn.config import RANDOM_STATE
from churn.features import build_preprocessor

# Best parameters found by Optuna (notebooks/11_model_xgboost.ipynb)
XGB_PARAMS = {
    "n_estimators": 549,
    "max_depth": 3,
    "learning_rate": 0.012364648589194201,
    "subsample": 0.8385491020232844,
    "colsample_bytree": 0.7701367315198817,
    "min_child_weight": 2,
    "reg_lambda": 0.18474314919990395,
}


def build_model(params: dict | None = None) -> Pipeline:
    """Preprocessing + XGBoost pipeline, with the tuned parameters by default."""
    params = params or XGB_PARAMS
    return Pipeline([
        ("preprocessor", build_preprocessor(scale_numeric=False)),
        ("model", XGBClassifier(**params, random_state=RANDOM_STATE, eval_metric="logloss")),
    ])