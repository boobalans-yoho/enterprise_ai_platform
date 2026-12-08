
import pandas as pd


def generate_eda_report(df: pd.DataFrame) -> dict:
    """
    Generate an exploratory data analysis report.
    """

    if df.empty:
        return {
            "total_rows": 0,
            "total_columns": 0,
            "message": "Dataset is empty",
        }

    report = {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "data_types": {
            column: str(dtype)
            for column, dtype in df.dtypes.items()
        },
        "missing_values": {
            column: int(count)
            for column, count in df.isnull().sum().items()
        },
        "duplicate_rows": int(df.duplicated().sum()),
        "numeric_summary": (
            df.describe()
            .select_dtypes(include=["number"])
            .to_dict()
        ),
        "categorical_summary": {
            column: df[column].value_counts()
            .head(10).to_dict()
            for column in df.select_dtypes(
                include=["object", "category"]
            ).columns
        },
    }

    return report
