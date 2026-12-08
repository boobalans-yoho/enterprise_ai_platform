
def query_sales(
    records: list[dict],
    region: str | None = None,
    month: str | None = None,
) -> dict:
    """Calculate sales totals from supplied sales records."""

    if not isinstance(records, list):
        raise ValueError("Sales records must be a list")

    filtered = []

    for record in records:
        if not isinstance(record, dict):
            continue

        if region and str(record.get("region", "")).lower() != region.lower():
            continue

        if month and str(record.get("month", "")).lower() != month.lower():
            continue

        filtered.append(record)

    total_sales = 0.0

    for record in filtered:
        try:
            total_sales += float(record.get("sales", 0))
        except (TypeError, ValueError):
            continue

    return {
        "status": "success",
        "region": region,
        "month": month,
        "records_found": len(filtered),
        "total_sales": round(total_sales, 2),
        "records": filtered,
    }
