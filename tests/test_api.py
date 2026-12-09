import pytest
from fastapi.testclient import TestClient

from churn.api import Customer, app, to_features
from churn.config import DB_PATH, FEATURES, MODEL_PATH
from churn.data import load_features

EXAMPLE = Customer.model_config["json_schema_extra"]["examples"][0]


def test_to_features_returns_model_columns():
    X = to_features(Customer(**EXAMPLE))
    assert list(X.columns) == FEATURES
    assert bool(X.loc[0, "has_internet"]) is True
    assert X.loc[0, "nb_services"] == 1


def test_features_match_dbt_mart():
    """The API must compute derived features exactly like the dbt mart."""
    if not DB_PATH.exists():
        pytest.skip("Run scripts/ingest.py and dbt build first")
    df = load_features()
    input_cols = list(Customer.model_fields)
    for _, row in df.iterrows():
        values = {col: row[col].item() if hasattr(row[col], "item") else row[col] for col in input_cols}
        X = to_features(Customer(**values))
        assert X.loc[0, "nb_services"] == row["nb_services"]
        assert bool(X.loc[0, "has_internet"]) == bool(row["has_internet"])


@pytest.fixture(scope="module")
def client():
    if not MODEL_PATH.exists():
        pytest.skip("Run scripts/train.py first")
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_loaded": True}


def test_predict_returns_probability(client):
    response = client.post("/predict", json=EXAMPLE)
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["churn_probability"] <= 1
    assert body["will_churn"] == (body["churn_probability"] >= body["threshold"])


def test_predict_rejects_negative_tenure(client):
    response = client.post("/predict", json={**EXAMPLE, "tenure_months": -5})
    assert response.status_code == 422