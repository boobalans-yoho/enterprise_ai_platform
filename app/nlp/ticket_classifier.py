import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score, classification_report


def train_ticket_classifier(
    df: pd.DataFrame,
    text_column: str = "ticket_text",
    target_column: str = "category"
):
    if text_column not in df.columns:
        raise KeyError(f"Missing text column: {text_column}")

    if target_column not in df.columns:
        raise KeyError(f"Missing target column: {target_column}")

    data = df[[text_column, target_column]].dropna().copy()

    data[text_column] = data[text_column].astype(str).str.strip()
    data = data[data[text_column] != ""]

    if len(data) < 10:
        raise ValueError("At least 10 valid ticket records are required")

    if data[target_column].nunique() < 2:
        raise ValueError("At least 2 categories are required")

    if data[target_column].value_counts().min() < 2:
        raise ValueError("Each category must have at least 2 records")

    X = data[text_column]
    y = data[target_column]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y
    )

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            max_features=5000
        )),
        ("classifier", LogisticRegression(max_iter=1000))
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "f1_score": float(f1_score(
            y_test,
            predictions,
            average="weighted",
            zero_division=0
        )),
        "classification_report": classification_report(
            y_test,
            predictions,
            zero_division=0,
            output_dict=True
        )
    }

    return {
        "model": model,
        "metrics": metrics
    }


def predict_ticket_category(model, ticket_text: str) -> dict:
    if not isinstance(ticket_text, str) or not ticket_text.strip():
        raise ValueError("Ticket text cannot be empty")

    prediction = model.predict([ticket_text])[0]
    probabilities = model.predict_proba([ticket_text])[0]

    return {
        "ticket_text": ticket_text,
        "predicted_category": str(prediction),
        "confidence": round(float(max(probabilities)), 4)
    }