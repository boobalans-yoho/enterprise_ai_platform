import asyncio

import numpy as np
import pandas as pd
import pytest

import app.main as main_module
from app.main import lifespan, root
from app.ml.preprocessing import (
    build_preprocessing_pipeline,
    preprocess_data,
)


# MAIN APPLICATION TESTS

def test_root_endpoint_response():
    result = asyncio.run(root())

    assert result["application"] == main_module.settings.APP_NAME
    assert result["status"] == "running"
    assert result["docs"] == "/docs"
    assert result["health"] == "/health"


def test_lifespan_database_connection_and_shutdown(monkeypatch):
    calls = []

    class FakeConnection:
        def __enter__(self):
            calls.append("connect")
            return self

        def __exit__(self, *args):
            calls.append("connection_closed")

        def exec_driver_sql(self, query):
            calls.append(query)

    class FakeEngine:
        def connect(self):
            return FakeConnection()

        def dispose(self):
            calls.append("dispose")

    monkeypatch.setattr(main_module, "engine", FakeEngine())

    async def run_lifespan():
        async with lifespan(main_module.app):
            calls.append("application_running")

    asyncio.run(run_lifespan())

    assert calls == [
        "connect",
        "SELECT 1",
        "connection_closed",
        "application_running",
        "dispose",
    ]


# PREPROCESSING TESTS

def test_preprocessing_rejects_empty_dataframe():
    with pytest.raises(ValueError, match="Dataset cannot be empty"):
        build_preprocessing_pipeline(pd.DataFrame())


def test_preprocessing_rejects_unsupported_columns():
    df = pd.DataFrame({
        "created_at": pd.to_datetime(
            ["2026-01-01", "2026-01-02"]
        )
    })

    with pytest.raises(
        ValueError,
        match="No supported feature columns",
    ):
        build_preprocessing_pipeline(df)


def test_preprocessing_numeric_only():
    df = pd.DataFrame({
        "age": [20, 30, 40],
        "salary": [20000, 30000, 40000],
    })

    pipeline = build_preprocessing_pipeline(df)
    transformed = pipeline.fit_transform(df)

    assert transformed.shape == (3, 2)


def test_preprocessing_categorical_only():
    df = pd.DataFrame({
        "department": ["Sales", "HR", "Sales"],
        "city": ["Chennai", "Mumbai", "Delhi"],
    })

    pipeline = build_preprocessing_pipeline(df)
    transformed = pipeline.fit_transform(df)

    assert transformed.shape[0] == 3
    assert transformed.shape[1] >= 2


def test_preprocessing_mixed_numeric_and_categorical():
    df = pd.DataFrame({
        "age": [20, 30, 40],
        "salary": [20000, 30000, 40000],
        "department": ["Sales", "HR", "Sales"],
    })

    pipeline = build_preprocessing_pipeline(df)
    transformed = pipeline.fit_transform(df)

    assert transformed.shape[0] == 3
    assert transformed.shape[1] >= 3


def test_preprocess_data_fits_and_transforms():
    df = pd.DataFrame({
        "age": [20, np.nan, 40],
        "department": ["Sales", "HR", "Sales"],
    })

    pipeline, transformed = preprocess_data(df)

    assert pipeline is not None
    assert transformed.shape[0] == 3
    assert transformed.shape[1] >= 2


