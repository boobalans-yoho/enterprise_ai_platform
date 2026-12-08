
import pandas as pd

from sklearn.base import clone
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.ml.preprocessing import build_preprocessing_pipeline


def train_revenue_models(
    df: pd.DataFrame,
    target_column: str = "revenue",
) -> dict:
    """Train and compare revenue regression models."""

    if target_column not in df.columns:
        raise KeyError(f"Target column '{target_column}' not found")

    if len(df) < 10:
        raise ValueError("At least 10 records are required")

    X = df.drop(columns=[target_column])
    y = df[target_column]

    if not pd.api.types.is_numeric_dtype(y):
        raise ValueError("Revenue target must be numeric")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    preprocessing = build_preprocessing_pipeline(X)

    models = {
        "linear_regression": LinearRegression(),
        "ridge": Ridge(alpha=1.0),
        "lasso": Lasso(alpha=0.1, max_iter=5000),
    }

    results = {}
    trained_models = {}

    for name, estimator in models.items():
        model = Pipeline([
            ("preprocessing", clone(preprocessing)),
            ("regressor", estimator),
        ])

        model.fit(X_train, y_train)
        predictions = model.predict(X_test)

        results[name] = {
            "mae": float(mean_absolute_error(y_test, predictions)),
            "mse": float(mean_squared_error(y_test, predictions)),
            "rmse": float(mean_squared_error(y_test, predictions) ** 0.5),
            "r2_score": float(r2_score(y_test, predictions)),
        }

        trained_models[name] = model

    return {
        "results": results,
        "models": trained_models,
    }
