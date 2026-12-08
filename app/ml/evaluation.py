
import json
from pathlib import Path

import pandas as pd


def save_model_evaluation(
    results: dict,
    output_path: str = "reports/model_evaluation",
) -> str:
    """
    Save model evaluation metrics as a JSON report.
    """

    directory = Path(output_path)
    directory.mkdir(parents=True, exist_ok=True)

    # Exclude trained model objects from the report.
    metrics = results.get("results", results)

    report = {
        "models": metrics,
        "model_count": len(metrics),
    }

    file_path = directory / "evaluation_report.json"

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, default=str)

    return str(file_path)


def compare_models(results: dict) -> pd.DataFrame:
    """
    Compare models using their available evaluation metrics.
    """

    metrics = results.get("results", results)

    if not metrics:
        raise ValueError("No model evaluation results available")

    comparison = pd.DataFrame.from_dict(
        metrics,
        orient="index",
    )

    comparison.index.name = "model"
    return comparison.reset_index()
