import pandas as pd


def merge_dataframes(
    customers: pd.DataFrame,
    sales: pd.DataFrame,
    join_type: str = "left",
    join_key: str = "customer_id"
) -> pd.DataFrame:
    """
    Merge customer and sales datasets.

    Supported joins: inner, left, outer.
    """

    supported_joins = {"inner", "left", "outer"}

    if join_type not in supported_joins:
        raise ValueError(
            "join_type must be inner, left, or outer"
        )

    if join_key not in customers.columns:
        raise KeyError(
            f"{join_key} missing from customers dataset"
        )

    if join_key not in sales.columns:
        raise KeyError(
            f"{join_key} missing from sales dataset"
        )

    merged = pd.merge(
        customers,
        sales,
        on=join_key,
        how=join_type,
        suffixes=("_customer", "_sales"),
        indicator=True
    )

    return merged


def merge_all(
    customers: pd.DataFrame,
    sales: pd.DataFrame
) -> dict[str, pd.DataFrame]:
    """
    Generate inner, left and outer join results.
    """

    return {
        join_type: merge_dataframes(
            customers,
            sales,
            join_type=join_type
        )
        for join_type in ("inner", "left", "outer")
    }