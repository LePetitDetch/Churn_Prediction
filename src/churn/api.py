"""REST API serving churn predictions."""

import os

# Must be set before numpy is imported (see OpenBLAS issue on Windows)
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from contextlib import asynccontextmanager
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

from churn.config import DECISION_THRESHOLD, FEATURES, MODEL_PATH

SERVICE_COLS = [
    "has_phone_service",
    "has_multiple_lines",
    "has_online_security",
    "has_online_backup",
    "has_device_protection",
    "has_tech_support",
    "has_streaming_tv",
    "has_streaming_movies",
]


class Customer(BaseModel):
    gender: Literal["Female", "Male"]
    is_senior_citizen: bool
    has_partner: bool
    has_dependents: bool
    tenure_months: int = Field(ge=0, description="Months since the customer joined")
    contract_type: Literal["Month-to-month", "One year", "Two year"]
    has_paperless_billing: bool
    payment_method: Literal[
        "Bank transfer (automatic)",
        "Credit card (automatic)",
        "Electronic check",
        "Mailed check",
    ]
    internet_service: Literal["DSL", "Fiber optic", "No"]
    has_phone_service: bool
    has_multiple_lines: bool
    has_online_security: bool
    has_online_backup: bool
    has_device_protection: bool
    has_tech_support: bool
    has_streaming_tv: bool
    has_streaming_movies: bool
    monthly_charges: float = Field(gt=0)
    total_charges: float = Field(ge=0)

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "gender": "Female",
                    "is_senior_citizen": False,
                    "has_partner": False,
                    "has_dependents": False,
                    "tenure_months": 2,
                    "contract_type": "Month-to-month",
                    "has_paperless_billing": True,
                    "payment_method": "Electronic check",
                    "internet_service": "Fiber optic",
                    "has_phone_service": True,
                    "has_multiple_lines": False,
                    "has_online_security": False,
                    "has_online_backup": False,
                    "has_device_protection": False,
                    "has_tech_support": False,
                    "has_streaming_tv": False,
                    "has_streaming_movies": False,
                    "monthly_charges": 75.5,
                    "total_charges": 151.0,
                }
            ]
        }
    }


class Prediction(BaseModel):
    churn_probability: float
    will_churn: bool
    threshold: float


def to_features(customer: Customer) -> pd.DataFrame:
    """Build the model input, recomputing the features derived in the dbt mart."""
    row = customer.model_dump()
    row["has_internet"] = customer.internet_service != "No"
    row["nb_services"] = sum(int(row[col]) for col in SERVICE_COLS)
    return pd.DataFrame([row])[FEATURES]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = joblib.load(MODEL_PATH)
    yield


app = FastAPI(title="Churn Prediction API", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health(request: Request) -> dict:
    return {"status": "ok", "model_loaded": hasattr(request.app.state, "model")}


@app.post("/predict", response_model=Prediction)
def predict(customer: Customer, request: Request) -> Prediction:
    proba = float(request.app.state.model.predict_proba(to_features(customer))[0, 1])
    return Prediction(
        churn_probability=round(proba, 4),
        will_churn=proba >= DECISION_THRESHOLD,
        threshold=DECISION_THRESHOLD,
    )