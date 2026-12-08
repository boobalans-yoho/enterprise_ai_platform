
import pandas as pd


def aggregate_customer_data(
    df: pd.DataFrame,
    customer_column: str = "customer_id",
    revenue_column: str = "revenue",
) -> pd.DataFrame:
    """
    Aggregate transaction data by customer.
    """

    if customer_column not in df.columns:
        raise KeyError(f"Missing column: {customer_column}")

    if revenue_column not in df.columns:
        raise KeyError(f"Missing column: {revenue_column}")

    result = (
        df.groupby(customer_column)
        .agg(
            total_revenue=(revenue_column, "sum"),
            average_revenue=(revenue_column, "mean"),
            transaction_count=(revenue_column, "count"),
        )
        .reset_index()
    )

    return result


def summarize_numeric_columns(df: pd.DataFrame) -> dict:
    """Summarize all numeric columns."""

    numeric_df = df.select_dtypes(include="number")

    if numeric_df.empty:
        return {}

    return numeric_df.agg(
        ["sum", "mean", "min", "max"]
    ).to_dict()
