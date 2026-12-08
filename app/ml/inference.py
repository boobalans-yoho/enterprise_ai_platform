
import pandas as pd


def predict_churn(model, customer_data: dict) -> dict:
    """Predict whether a customer is likely to churn."""

    if not isinstance(customer_data, dict) or not customer_data:
        raise ValueError("Customer data must be a non-empty dictionary")

    customer_df = pd.DataFrame([customer_data])

    prediction = int(model.predict(customer_df)[0])

    probability = None
    if hasattr(model, "predict_proba"):
        probability = float(model.predict_proba(customer_df)[0][1])

    return {
        "prediction": prediction,
        "churn_status": "High Risk" if prediction == 1 else "Low Risk",
        "churn_probability": probability,
    }


def predict_revenue(model, customer_data: dict) -> dict:
    """Predict revenue for a customer."""

    if not isinstance(customer_data, dict) or not customer_data:
        raise ValueError("Customer data must be a non-empty dictionary")

    customer_df = pd.DataFrame([customer_data])

    prediction = float(model.predict(customer_df)[0])

    return {
        "predicted_revenue": round(prediction, 2),
        "currency": "INR",
    }
