from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "warehouse" / "churn.duckdb"

RANDOM_STATE = 42
TARGET = "is_churned"

CATEGORICAL_COLS = ["gender", "contract_type", "payment_method", "internet_service"]
NUMERIC_COLS = ["tenure_months", "monthly_charges", "total_charges", "nb_services"]
BOOLEAN_COLS = [
    "is_senior_citizen",
    "has_partner",
    "has_dependents",
    "has_paperless_billing",
    "has_phone_service",
    "has_multiple_lines",
    "has_online_security",
    "has_online_backup",
    "has_device_protection",
    "has_tech_support",
    "has_streaming_tv",
    "has_streaming_movies",
    "has_internet",
]
FEATURES = CATEGORICAL_COLS + NUMERIC_COLS + BOOLEAN_COLS