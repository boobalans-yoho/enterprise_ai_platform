import pandas as pd


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean a dataframe:
    - Standardize column names
    - Remove unwanted spaces
    - Replace empty strings with missing values
    - Remove duplicate records
    """

    if df.empty:
        return df.copy()

    cleaned = df.copy()

    # Standardize column names
    cleaned.columns = (
        cleaned.columns
        .astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
    )

    # Remove extra spaces from text values
    for column in cleaned.select_dtypes(include=["object"]).columns:
        cleaned[column] = cleaned[column].apply(
            lambda value: value.strip()
            if isinstance(value, str)
            else value
        )

    # Replace empty strings with missing values
    cleaned = cleaned.replace(
        r"^\s*$",
        pd.NA,
        regex=True
    )

    # Remove duplicate rows
    cleaned = cleaned.drop_duplicates()

    # Reset row index
    cleaned = cleaned.reset_index(drop=True)

    return cleaned


def clean_missing_values(
    df: pd.DataFrame,
    strategy: str = "preserve"
) -> pd.DataFrame:

    cleaned = df.copy()

    if strategy == "preserve":
        return cleaned

    if strategy == "drop":
        return cleaned.dropna().reset_index(drop=True)

    if strategy == "fill":

        for column in cleaned.columns:

            if pd.api.types.is_numeric_dtype(cleaned[column]):
                median_value = cleaned[column].median()

                if pd.notna(median_value):
                    cleaned[column] = cleaned[column].fillna(
                        median_value
                    )

            else:
                cleaned[column] = cleaned[column].fillna(
                    "Unknown"
                )

        return cleaned

    raise ValueError(
        "Invalid strategy. Use preserve, drop, or fill."
    )