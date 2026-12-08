import pandas as pd
import pytest

import app.ingestion.pipeline as pipeline


def test_process_file_success(monkeypatch):
    raw = pd.DataFrame({"name": ["Arun", "Bala"], "age": [25, 30]})
    cleaned = pd.DataFrame({"name": ["Arun"], "age": [25]})

    calls = {}

    def fake_load_file(path):
        calls["load"] = path
        return raw

    def fake_clean_dataframe(data):
        calls["clean"] = data
        return cleaned

    monkeypatch.setattr(pipeline, "load_file", fake_load_file)
    monkeypatch.setattr(pipeline, "clean_dataframe", fake_clean_dataframe)

    result = pipeline.process_file("data/customers.csv")

    assert result["filename"] == "customers.csv"
    assert result["rows"] == 1
    assert result["columns"] == ["name", "age"]
    assert result["data"] is cleaned
    assert calls["load"] == "data/customers.csv"
    assert calls["clean"] is raw


def test_process_file_rejects_non_dataframe(monkeypatch):
    monkeypatch.setattr(pipeline, "load_file", lambda path: ["not", "a", "dataframe"])

    with pytest.raises(ValueError, match="Expected a tabular file"):
        pipeline.process_file("data/invalid.txt")


def test_process_and_merge_default_join(monkeypatch):
    customers = {
        "rows": 2,
        "data": pd.DataFrame({"customer_id": [1, 2]})
    }
    sales = {
        "rows": 3,
        "data": pd.DataFrame({"customer_id": [1, 1, 2]})
    }
    merged = pd.DataFrame({
        "customer_id": [1, 1, 2],
        "amount": [100, 200, 300]
    })

    paths = []
    merge_calls = {}

    def fake_process_file(path):
        paths.append(path)
        return customers if path == "customers.csv" else sales

    def fake_merge(left, right, join_type):
        merge_calls["left"] = left
        merge_calls["right"] = right
        merge_calls["join_type"] = join_type
        return merged

    monkeypatch.setattr(pipeline, "process_file", fake_process_file)
    monkeypatch.setattr(pipeline, "merge_dataframes", fake_merge)

    result = pipeline.process_and_merge("customers.csv", "sales.csv")

    assert paths == ["customers.csv", "sales.csv"]
    assert result["customers_processed"] == 2
    assert result["sales_processed"] == 3
    assert result["join_type"] == "left"
    assert result["merged_rows"] == 3
    assert result["merged_data"] is merged
    assert merge_calls["left"] is customers["data"]
    assert merge_calls["right"] is sales["data"]
    assert merge_calls["join_type"] == "left"


def test_process_and_merge_custom_join_type(monkeypatch):
    customers = {
        "rows": 4,
        "data": pd.DataFrame({"id": [1, 2, 3, 4]})
    }
    sales = {
        "rows": 2,
        "data": pd.DataFrame({"id": [1, 2]})
    }
    merged = pd.DataFrame({"id": [1, 2]})

    monkeypatch.setattr(
        pipeline,
        "process_file",
        lambda path: customers if path == "c.csv" else sales
    )

    captured = {}

    def fake_merge(left, right, join_type):
        captured["join_type"] = join_type
        return merged

    monkeypatch.setattr(pipeline, "merge_dataframes", fake_merge)

    result = pipeline.process_and_merge("c.csv", "s.csv", join_type="inner")

    assert result["join_type"] == "inner"
    assert result["merged_rows"] == 2
    assert captured["join_type"] == "inner"
