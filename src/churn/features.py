from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from churn.config import BOOLEAN_COLS, CATEGORICAL_COLS, NUMERIC_COLS


def build_preprocessor(scale_numeric: bool = True) -> ColumnTransformer:
    """One-hot encode categories, optionally scale numbers, pass booleans through."""
    numeric_step = StandardScaler() if scale_numeric else "passthrough"
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLS),
        ("num", numeric_step, NUMERIC_COLS),
        ("bool", "passthrough", BOOLEAN_COLS),
    ])