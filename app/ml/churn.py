
import pandas as pd

from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report,
)

from xgboost import XGBClassifier

from app.ml.preprocessing import build_preprocessing_pipeline


def train_churn_models(
    df: pd.DataFrame,
    target_column: str = "churn",
) -> dict:
    """
    Train and compare four churn classification models.
    """

    if target_column not in df.columns:
        raise KeyError(f"Target column '{target_column}' not found")

    if df[target_column].nunique() != 2:
        raise ValueError("Churn target must contain exactly two classes")

    if len(df) < 10:
        raise ValueError("At least 10 records are required")

    X = df.drop(columns=[target_column])
    y = df[target_column]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    preprocessing = build_preprocessing_pipeline(X)

    models = {
        "logistic_regression": LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
        ),
        "decision_tree": DecisionTreeClassifier(
            max_depth=5,
            random_state=42,
            class_weight="balanced",
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=100,
            random_state=42,
            class_weight="balanced",
        ),
        "xgboost": XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            eval_metric="logloss",
            random_state=42,
            n_jobs=4,
        ),
    }

    results = {}
    trained_models = {}

    for name, estimator in models.items():

        model = Pipeline(
            steps=[
                ("preprocessing", clone(preprocessing)),
                ("classifier", estimator),
            ]
        )

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)
        probabilities = model.predict_proba(X_test)[:, 1]

        results[name] = {
            "accuracy": float(
                accuracy_score(y_test, predictions)
            ),
            "f1_score": float(
                f1_score(y_test, predictions, zero_division=0)
            ),
            "roc_auc": float(
                roc_auc_score(y_test, probabilities)
            ),
            "confusion_matrix": confusion_matrix(
                y_test, predictions
            ).tolist(),
            "classification_report": classification_report(
                y_test,
                predictions,
                zero_division=0,
                output_dict=True,
            ),
        }

        trained_models[name] = model

    return {
        "results": results,
        "models": trained_models,
    }
