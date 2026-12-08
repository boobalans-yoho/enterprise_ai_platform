
def update_customer(
    customer_id: str,
    updates: dict,
    customers: dict,
) -> dict:
    """Update a customer in the supplied customer store."""

    if not customer_id:
        raise ValueError("Customer ID is required")

    if not isinstance(updates, dict) or not updates:
        raise ValueError("Updates must be a non-empty dictionary")

    if not isinstance(customers, dict):
        raise ValueError("Customers must be a dictionary")

    if customer_id not in customers:
        return {
            "status": "not_found",
            "customer_id": customer_id,
        }

    customers[customer_id].update(updates)

    return {
        "status": "success",
        "customer_id": customer_id,
        "updated_fields": list(updates.keys()),
        "customer": customers[customer_id].copy(),
    }


def get_customer(customer_id: str, customers: dict) -> dict:
    """Retrieve a customer by ID."""

    customer = customers.get(customer_id)

    if customer is None:
        return {
            "status": "not_found",
            "customer_id": customer_id,
        }

    return {
        "status": "success",
        "customer": customer.copy(),
    }
