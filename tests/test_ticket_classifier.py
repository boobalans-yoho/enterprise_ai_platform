import pandas as pd
import pytest

from app.nlp.ticket_classifier import (
    train_ticket_classifier,
    predict_ticket_category,
)


def make_dataset():
    rows = []
    for i in range(10):
        rows.append({
            "ticket_text": f"payment failed transaction issue invoice {i}",
            "category": "billing",
        })
        rows.append({
            "ticket_text": f"cannot login password account access {i}",
            "category": "technical",
        })
    return pd.DataFrame(rows)


def test_missing_text_column():
    df = pd.DataFrame({"category": ["a"] * 10})

    with pytest.raises(KeyError, match="Missing text column"):
        train_ticket_classifier(df)


def test_missing_target_column():
    df = pd.DataFrame({"ticket_text": ["hello"] * 10})

    with pytest.raises(KeyError, match="Missing target column"):
        train_ticket_classifier(df)


def test_insufficient_valid_records():
    df = pd.DataFrame({
        "ticket_text": ["hello", None, " ", "world"],
        "category": ["a", "a", "b", "b"],
    })

    with pytest.raises(ValueError, match="At least 10 valid ticket records"):
        train_ticket_classifier(df)


def test_only_one_category():
    df = pd.DataFrame({
        "ticket_text": [f"ticket text {i}" for i in range(12)],
        "category": ["billing"] * 12,
    })

    with pytest.raises(ValueError, match="At least 2 categories"):
        train_ticket_classifier(df)


def test_category_with_one_record():
    df = pd.DataFrame({
        "ticket_text": [f"ticket text {i}" for i in range(11)],
        "category": ["billing"] * 10 + ["technical"],
    })

    with pytest.raises(ValueError, match="Each category must have at least 2 records"):
        train_ticket_classifier(df)


def test_train_classifier_success():
    result = train_ticket_classifier(make_dataset())

    assert "model" in result
    assert "metrics" in result
    assert 0 <= result["metrics"]["accuracy"] <= 1
    assert 0 <= result["metrics"]["f1_score"] <= 1
    assert isinstance(result["metrics"]["classification_report"], dict)


def test_train_classifier_custom_columns():
    df = make_dataset().rename(columns={
        "ticket_text": "description",
        "category": "label",
    })

    result = train_ticket_classifier(
        df,
        text_column="description",
        target_column="label",
    )

    assert result["model"] is not None
    assert result["metrics"]["accuracy"] >= 0


def test_training_drops_missing_values_and_blank_text():
    df = make_dataset()
    df.loc[0, "ticket_text"] = None
    df.loc[1, "category"] = None
    df.loc[2, "ticket_text"] = "   "

    result = train_ticket_classifier(df)

    assert result["model"] is not None


def test_predict_ticket_category_success():
    result = train_ticket_classifier(make_dataset())
    prediction = predict_ticket_category(
        result["model"],
        "payment invoice transaction failed",
    )

    assert prediction["ticket_text"] == "payment invoice transaction failed"
    assert prediction["predicted_category"] in ["billing", "technical"]
    assert 0 <= prediction["confidence"] <= 1
    assert len(str(prediction["confidence"]).split(".")[-1]) <= 4


@pytest.mark.parametrize("text", ["", "   ", "\n\t", None, 123])
def test_predict_empty_or_invalid_ticket_text(text):
    class DummyModel:
        def predict(self, values):
            return ["billing"]

        def predict_proba(self, values):
            return [[1.0]]

    with pytest.raises(ValueError, match="Ticket text cannot be empty"):
        predict_ticket_category(DummyModel(), text)


def test_prediction_stringifies_category():
    class DummyModel:
        def predict(self, values):
            return [123]

        def predict_proba(self, values):
            return [ [0.2, 0.8] ]

    result = predict_ticket_category(DummyModel(), "sample ticket")

    assert result["predicted_category"] == "123"
    assert result["confidence"] == 0.8
