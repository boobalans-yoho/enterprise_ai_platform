import json
import pytest
import numpy as np
import pandas as pd

from app.ml.evaluation import save_model_evaluation, compare_models
from app.ml.inference import predict_churn, predict_revenue
from app.ml.revenue import train_revenue_models


class MockChurnModel:
    def predict(self, data):
        return [1]

    def predict_proba(self, data):
        return [[0.2, 0.8]]


class MockLowRiskModel:
    def predict(self, data):
        return [0]


class MockRevenueModel:
    def predict(self, data):
        return [1250.567]


def test_save_model_evaluation_creates_json_report(tmp_path):
    results = {"linear": {"accuracy": 0.95}}
    path = save_model_evaluation(results, str(tmp_path))

    import json
    from pathlib import Path

    report = json.loads(Path(path).read_text(encoding="utf-8"))
    assert report["model_count"] == 1
    assert report["models"] == results


def test_save_model_evaluation_nested_results(tmp_path):
    results = {"results": {"ridge": {"mae": 10}}}
    path = save_model_evaluation(results, str(tmp_path))

    import json
    from pathlib import Path

    report = json.loads(Path(path).read_text(encoding="utf-8"))
    assert report["models"] == results["results"]


def test_compare_models_returns_dataframe():
    result = compare_models({"linear": {"mae": 10}, "ridge": {"mae": 8}})
    assert isinstance(result, pd.DataFrame)
    assert list(result["model"]) == ["linear", "ridge"]


def test_compare_models_nested_results():
    result = compare_models({"results": {"ridge": {"mae": 8}}})
    assert result.iloc[0]["model"] == "ridge"


def test_compare_models_empty_results():
    with pytest.raises(ValueError, match="No model evaluation"):
        compare_models({})


def test_predict_churn_high_risk():
    result = predict_churn(MockChurnModel(), {"age": 30})
    assert result["prediction"] == 1
    assert result["churn_status"] == "High Risk"
    assert result["churn_probability"] == 0.8


def test_predict_churn_low_risk():
    result = predict_churn(MockLowRiskModel(), {"age": 40})
    assert result["churn_status"] == "Low Risk"
    assert result["churn_probability"] is None


def test_predict_churn_invalid_data():
    with pytest.raises(ValueError):
        predict_churn(MockChurnModel(), {})


def test_predict_revenue_success():
    result = predict_revenue(MockRevenueModel(), {"age": 35})
    assert result["predicted_revenue"] == 1250.57
    assert result["currency"] == "INR"


def test_predict_revenue_invalid_data():
    with pytest.raises(ValueError):
        predict_revenue(MockRevenueModel(), {})


def make_revenue_data(rows=30):
    return pd.DataFrame({
        "age": np.arange(20, 20 + rows),
        "purchase_count": np.arange(1, rows + 1),
        "revenue": np.arange(1000, 1000 + rows * 100, 100),
    })


def test_train_revenue_models_success():
    result = train_revenue_models(make_revenue_data())
    assert len(result["models"]) == 3
    assert len(result["results"]) == 3


def test_train_revenue_models_metrics():
    result = train_revenue_models(make_revenue_data())
    for metrics in result["results"].values():
        assert set(metrics) == {"mae", "mse", "rmse", "r2_score"}


def test_train_revenue_models_missing_target():
    with pytest.raises(KeyError):
        train_revenue_models(make_revenue_data().drop(columns=["revenue"]))


def test_train_revenue_models_insufficient_records():
    with pytest.raises(ValueError):
        train_revenue_models(make_revenue_data(9))


def test_train_revenue_models_non_numeric_target():
    df = make_revenue_data()
    df["revenue"] = ["invalid"] * len(df)
    with pytest.raises(ValueError):
        train_revenue_models(df)


from app.ml.segmentation import perform_customer_segmentation


def make_segmentation_data():
    return pd.DataFrame({
        "age": [20, 21, 22, 23, 24, 25, 50, 51, 52, 53, 54, 55],
        "income": [15, 16, 17, 18, 19, 20, 80, 82, 84, 86, 88, 90],
        "customer_name": [f"Customer_{i}" for i in range(12)],
    })


def test_customer_segmentation_success():
    result = perform_customer_segmentation(make_segmentation_data())

    assert "best_k" in result
    assert "model" in result
    assert "scaler" in result
    assert "cluster" in result["segmented_data"].columns


def test_customer_segmentation_model_results():
    result = perform_customer_segmentation(
        make_segmentation_data(), max_clusters=3
    )

    assert set(result["inertia"]) == {2, 3}
    assert set(result["silhouette_scores"]) == {2, 3}


def test_customer_segmentation_custom_columns():
    result = perform_customer_segmentation(
        make_segmentation_data(), columns=["age", "income"]
    )
    assert len(result["segmented_data"]) == 12


def test_customer_segmentation_missing_features():
    with pytest.raises(ValueError, match="At least two numeric features"):
        perform_customer_segmentation(
            make_segmentation_data(), columns=["age"]
        )


def test_customer_segmentation_missing_columns():
    with pytest.raises(KeyError, match="selected columns are missing"):
        perform_customer_segmentation(
            make_segmentation_data(), columns=["age", "unknown"]
        )


def test_customer_segmentation_insufficient_records():
    with pytest.raises(ValueError, match="At least three records"):
        perform_customer_segmentation(make_segmentation_data().head(2))


def test_customer_segmentation_unresolved_missing_values():
    df = make_segmentation_data()
    df["income"] = float("nan")

    with pytest.raises(ValueError, match="unresolved missing values"):
        perform_customer_segmentation(df)
