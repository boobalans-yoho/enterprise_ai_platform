
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


def perform_customer_segmentation(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    max_clusters: int = 8,
) -> dict:
    """Perform KMeans customer segmentation."""

    if columns is None:
        columns = df.select_dtypes(
            include="number"
        ).columns.tolist()

    if len(columns) < 2:
        raise ValueError("At least two numeric features are required")

    if not set(columns).issubset(df.columns):
        raise KeyError("One or more selected columns are missing")

    if len(df) < 3:
        raise ValueError("At least three records are required")

    features = df[columns].copy()
    features = features.fillna(features.median())

    if features.isnull().any().any():
        raise ValueError("Selected features contain unresolved missing values")

    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(features)

    upper_limit = min(max_clusters, len(df) - 1)
    inertias = {}
    silhouettes = {}
    trained_models = {}

    for k in range(2, upper_limit + 1):
        model = KMeans(
            n_clusters=k,
            random_state=42,
            n_init=10,
        )

        labels = model.fit_predict(scaled_features)

        inertias[k] = float(model.inertia_)
        silhouettes[k] = float(
            silhouette_score(scaled_features, labels)
        )
        trained_models[k] = model

    best_k = max(silhouettes, key=silhouettes.get)
    best_model = trained_models[best_k]

    segmented_data = df.copy()
    segmented_data["cluster"] = best_model.labels_

    return {
        "best_k": best_k,
        "inertia": inertias,
        "silhouette_scores": silhouettes,
        "segmented_data": segmented_data,
        "model": best_model,
        "scaler": scaler,
    }
