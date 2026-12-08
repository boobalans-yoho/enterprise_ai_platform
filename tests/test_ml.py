import numpy as np
import pandas as pd
import pytest

from sklearn.datasets import make_classification

from app.ml.churn import train_churn_models


@pytest.fixture
def sample_dataframe():
    X, y = make_classification(
        n_samples=100,
        n_features=5,
        n_informative=3,
        n_redundant=0,
        random_state=42,
    )

    df = pd.DataFrame(
        X,
        columns=[f"feature_{i}" for i in range(X.shape[1])]
    )
    df["churn"] = y
    return df


def test_train_churn_models_returns_dictionary(sample_dataframe):
    result = train_churn_models(sample_dataframe)
    assert isinstance(result, dict)


def test_train_churn_models_returns_all_four_models(sample_dataframe):
    result = train_churn_models(sample_dataframe)

    expected = {
        "logistic_regression",
        "decision_tree",
        "random_forest",
        "xgboost",
    }

    assert set(result["models"].keys()) == expected
    assert set(result["results"].keys()) == expected


def test_model_metrics_are_valid(sample_dataframe):
    result = train_churn_models(sample_dataframe)

    for metrics in result["results"].values():
        assert 0 <= metrics["accuracy"] <= 1
        assert 0 <= metrics["f1_score"] <= 1
        assert 0 <= metrics["roc_auc"] <= 1
        assert len(metrics["confusion_matrix"]) == 2


def test_trained_models_can_predict(sample_dataframe):
    result = train_churn_models(sample_dataframe)

    for model in result["models"].values():
        predictions = model.predict(sample_dataframe.drop(columns=["churn"]))
        assert len(predictions) > 0
        assert set(np.unique(predictions)).issubset({0, 1})


def test_missing_target_column_raises_error():
    df = pd.DataFrame({"feature": range(20)})

    with pytest.raises(KeyError):
        train_churn_models(df)


def test_single_class_target_raises_error():
    df = pd.DataFrame({
        "feature": range(20),
        "churn": [0] * 20,
    })

    with pytest.raises(ValueError):
        train_churn_models(df)


def test_small_dataset_raises_error():
    df = pd.DataFrame({
        "feature": range(5),
        "churn": [0, 1, 0, 1, 0],
    })

    with pytest.raises(ValueError):
        train_churn_models(df)
