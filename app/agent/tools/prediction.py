
def predict_churn(model, features) -> dict:
    """Run churn prediction using a trained ML model."""

    if model is None:
        raise ValueError("A trained prediction model is required")

    if not hasattr(model, "predict"):
        raise ValueError("Model must provide a predict method")

    try:
        prediction = model.predict(features)

        result = prediction.tolist() if hasattr(
            prediction, "tolist"
        ) else prediction

        probability = None

        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(features)
            probability = probabilities.tolist()

        return {
            "status": "success",
            "prediction": result,
            "probabilities": probability,
        }

    except Exception as exc:
        return {
            "status": "error",
            "error": str(exc),
        }
