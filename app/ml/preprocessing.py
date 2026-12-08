
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_preprocessing_pipeline(
    df: pd.DataFrame,
) -> ColumnTransformer:
    """
    Build a preprocessing pipeline for numerical
    and categorical features.
    """

    if df.empty:
        raise ValueError("Dataset cannot be empty")

    numeric_features = df.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_features = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns.tolist()

    if not numeric_features and not categorical_features:
        raise ValueError("No supported feature columns found")

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    transformers = []

    if numeric_features:
        transformers.append(
            ("numeric", numeric_pipeline, numeric_features)
        )

    if categorical_features:
        transformers.append(
            ("categorical", categorical_pipeline, categorical_features)
        )

    return ColumnTransformer(transformers=transformers)


def preprocess_data(
    df: pd.DataFrame,
):
    """
    Fit and transform a dataset using the pipeline.
    """

    pipeline = build_preprocessing_pipeline(df)

    transformed_data = pipeline.fit_transform(df)

    return pipeline, transformed_data
