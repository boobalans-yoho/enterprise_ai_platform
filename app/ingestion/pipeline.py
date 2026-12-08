from pathlib import Path

import pandas as pd

from app.ingestion.loaders import load_file
from app.ingestion.cleaner import clean_dataframe
from app.ingestion.merger import merge_dataframes


def process_file(file_path: str):
    """
    Load and clean a CSV, Excel or JSON dataset.
    """

    data = load_file(file_path)

    if not isinstance(data, pd.DataFrame):
        raise ValueError(
            "Expected a tabular file: CSV, Excel or JSON"
        )

    cleaned_data = clean_dataframe(data)

    return {
        "filename": Path(file_path).name,
        "rows": len(cleaned_data),
        "columns": list(cleaned_data.columns),
        "data": cleaned_data
    }


def process_and_merge(
    customers_path: str,
    sales_path: str,
    join_type: str = "left"
):
    """
    Process customer and sales files and merge them.
    """

    customers = process_file(customers_path)
    sales = process_file(sales_path)

    merged = merge_dataframes(
        customers["data"],
        sales["data"],
        join_type=join_type
    )

    return {
        "customers_processed": customers["rows"],
        "sales_processed": sales["rows"],
        "join_type": join_type,
        "merged_rows": len(merged),
        "merged_data": merged
    }