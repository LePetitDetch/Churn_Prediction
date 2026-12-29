# Churn Prediction Pipeline

End-to-end pipeline that predicts which customers of a telecom operator are likely to cancel their subscription, from raw data to a REST API.

The focus is on building it the way a production data pipeline is built: an ELT warehouse with tested transformations, reproducible training with experiment tracking, and a validated prediction service.

## Architecture

```mermaid
flowchart LR
    A[Churn.csv] -->|scripts/ingest.py| B[(DuckDB<br/>raw)]
    B -->|dbt| C[staging<br/>clean and typed]
    C -->|dbt| D[marts<br/>customer_features]
    D -->|scripts/train.py| E[XGBoost model<br/>tracked in MLflow]
    E --> F[FastAPI<br/>/predict]
```

| Layer | What it does | Tools |
|---|---|---|
| Ingestion | Loads the raw CSV into the warehouse as-is, all columns as text | Python, DuckDB |
| Transformation | `staging`: renaming, typing, cleaning. `marts`: one row per customer with derived features. 15 data quality tests | dbt |
| Modeling | Baseline vs XGBoost, hyperparameter search with cross-validation, experiment tracking | scikit-learn, XGBoost, Optuna, MLflow |
| Serving | REST API with input validation and interactive docs | FastAPI, Pydantic |
| Testing | API tests and a feature parity check between the dbt mart and the API | pytest |

## Results

Dataset: [Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn), 7,043 customers, 26.5% churn. Because classes are imbalanced, models are compared on PR-AUC rather than accuracy.

| Model | PR-AUC (5-fold CV) | PR-AUC (test) | ROC-AUC (test) |
|---|---|---|---|
| Logistic regression (baseline) | 0.661 ± 0.019 | 0.635 | 0.842 |
| XGBoost, tuned with Optuna | 0.671 | 0.664 | 0.847 |

XGBoost is consistently slightly better, but the cross-validation gap (1 point) is within the baseline's variance: on this dataset, most of the signal is captured by a linear model. XGBoost was kept for its ability to model interactions, such as the number of services only lowering churn among internet customers.

Main churn drivers found during exploration: short tenure (53% churn in the first 6 months), month-to-month contracts, electronic check payments and fiber internet.

## Project structure

```
├── data/raw/              # Source CSV (not versioned)
├── notebooks/             # 0x: exploration, 1x: modeling
├── scripts/
│   ├── ingest.py          # CSV -> DuckDB raw layer
│   └── train.py           # Train, evaluate and save the model
├── src/churn/             # Python package
│   ├── config.py          # Paths, feature lists, settings
│   ├── data.py            # Load features, train/test split
│   ├── features.py        # Preprocessing pipeline
│   ├── model.py           # Tuned XGBoost pipeline
│   └── api.py             # FastAPI service
├── tests/                 # pytest
├── transform/             # dbt project (staging, marts, tests)
└── warehouse/             # DuckDB database (not versioned)
```

## Getting started

Requires Python 3.11+. Commands below are for Windows PowerShell.

```powershell
# 1. Environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pip install -e .

# 2. Data: download Telco-Customer-Churn.csv from Kaggle and save it as data/raw/Churn.csv

# 3. Build the warehouse
python scripts\ingest.py
cd transform
dbt build
cd ..

# 4. Train the model
python scripts\train.py

# 5. Run the tests
pytest -v

# 6. Start the API, then open http://127.0.0.1:8000/docs
uvicorn churn.api:app --reload
```

Experiment runs can be browsed with `mlflow ui --backend-store-uri sqlite:///mlflow.db`, and dbt documentation with lineage graph with `dbt docs generate` then `dbt docs serve` from the `transform` folder.

> **Windows note:** if importing XGBoost crashes with an OpenBLAS memory error, create a `.env` file at the project root containing `OPENBLAS_NUM_THREADS=1`. The training script and the API already set it.

## Example request

```json
POST /predict
{
  "gender": "Female", "is_senior_citizen": false, "has_partner": false, "has_dependents": false,
  "tenure_months": 2, "contract_type": "Month-to-month", "has_paperless_billing": true,
  "payment_method": "Electronic check", "internet_service": "Fiber optic",
  "has_phone_service": true, "has_multiple_lines": false, "has_online_security": false,
  "has_online_backup": false, "has_device_protection": false, "has_tech_support": false,
  "has_streaming_tv": false, "has_streaming_movies": false,
  "monthly_charges": 75.5, "total_charges": 151.0
}
```

The response contains the churn probability, the decision and the threshold used.

## Design decisions

- **Raw layer untouched**: ingestion copies the source as text. All cleaning lives in dbt, so any transformation can be fixed and replayed without re-ingesting.
- **One cleaning step, tested**: data quality tests (uniqueness, accepted values, not null) run on every `dbt build`.
- **No tuning on the test set**: hyperparameters are chosen with stratified 5-fold cross-validation on the training set only. The test set is never used for tuning, only to report the scores of the baseline, the default XGBoost and the tuned model.
- **Training-serving parity**: the API recomputes the features derived in the dbt mart, and a test checks on all 7,043 customers that both computations match.
- **Shared code in a package**: notebooks, scripts and the API import the same configuration and preprocessing.

## Possible improvements

- Choose the decision threshold from the business cost of each error instead of the default 0.5
- Containerize the API and run the pipeline and tests in CI with GitHub Actions
- Deploy the API