import duckdb
import pandas as pd
from sklearn.model_selection import train_test_split

from churn.config import DB_PATH, FEATURES, RANDOM_STATE, TARGET


def load_features() -> pd.DataFrame:
    """Read the feature table built by dbt."""
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute("select * from marts.customer_features").df()


def split_data(df: pd.DataFrame, test_size: float = 0.2):
    """Stratified train/test split, always the same for a given seed."""
    X = df[FEATURES]
    y = df[TARGET].astype(int)
    return train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=RANDOM_STATE
    )