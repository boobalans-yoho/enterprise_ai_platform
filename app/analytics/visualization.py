
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


def generate_charts(
    df: pd.DataFrame,
    output_dir: str = "reports/figures",
) -> list[str]:
    """
    Generate five exploratory data analysis charts.
    """

    if df.empty:
        raise ValueError("Cannot generate charts from an empty dataset")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    generated_files = []

    def save_chart(filename: str):
        path = output_path / filename
        plt.tight_layout()
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close()
        generated_files.append(str(path))

    # 1. Missing values chart
    missing = df.isnull().sum()
    plt.figure(figsize=(9, 5))
    missing.plot(kind="bar")
    plt.title("Missing Values by Column")
    plt.xlabel("Columns")
    plt.ylabel("Missing Count")
    save_chart("missing_values.png")

    # 2. Numeric distributions
    numeric_columns = df.select_dtypes(include="number").columns

    if len(numeric_columns) > 0:
        df[numeric_columns].hist(figsize=(10, 6), bins=10)
        plt.suptitle("Numeric Feature Distributions")
        path = output_path / "numeric_distributions.png"
        plt.tight_layout()
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close()
        generated_files.append(str(path))

        # 3. Correlation heatmap
        correlation = df[numeric_columns].corr()
        plt.figure(figsize=(8, 6))
        plt.imshow(correlation, cmap="coolwarm", aspect="auto")
        plt.colorbar(label="Correlation")
        plt.xticks(range(len(correlation.columns)), correlation.columns, rotation=45)
        plt.yticks(range(len(correlation.columns)), correlation.columns)
        plt.title("Numeric Feature Correlation")
        save_chart("correlation_heatmap.png")

        # 4. Box plot
        plt.figure(figsize=(9, 5))
        df[numeric_columns].plot(kind="box", ax=plt.gca())
        plt.title("Numeric Feature Box Plot")
        plt.ylabel("Values")
        save_chart("numeric_boxplot.png")

    # 5. Categorical distribution
    categorical_columns = df.select_dtypes(
        include=["object", "category"]
    ).columns

    if len(categorical_columns) > 0:
        column = categorical_columns[0]
        counts = df[column].value_counts().head(10)

        plt.figure(figsize=(9, 5))
        counts.plot(kind="bar")
        plt.title(f"Distribution of {column}")
        plt.xlabel(column)
        plt.ylabel("Count")
        save_chart("categorical_distribution.png")

    return generated_files
