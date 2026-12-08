
from pathlib import Path
import csv
import json

OUTPUT_DIR = Path("data/knowledge_base")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

departments = [
    "Electronics", "Home Appliances", "Fashion", "Furniture", "Computers",
    "Mobile Devices", "Accessories", "Kitchen Appliances", "Gaming", "Networking"
]

issues = [
    "delivery delay", "damaged product", "payment failure",
    "refund request", "warranty claim", "product replacement",
    "installation issue", "incorrect item delivered", "missing accessory",
    "account login problem"
]

resolutions = [
    "The support team arranged priority delivery.",
    "A replacement request was approved after inspection.",
    "The refund was initiated and confirmation was sent.",
    "The technical team resolved the reported issue.",
    "The warranty claim was reviewed and approved.",
    "The customer received troubleshooting instructions.",
    "The missing accessory was dispatched separately.",
    "The payment issue was escalated to the billing team.",
    "The service team scheduled a follow-up appointment.",
    "The order details were corrected by customer support."
]

statuses = ["Resolved", "In Progress", "Escalated", "Pending"]
priorities = ["Low", "Medium", "High", "Critical"]

documents = []

for i in range(1, 61):
    customer_id = f"CUST-{1000 + i}"
    ticket_id = f"TICKET-{2000 + i}"

    department = departments[(i - 1) % len(departments)]
    issue = issues[(i - 1) % len(issues)]
    resolution = resolutions[(i - 1) % len(resolutions)]
    status = statuses[(i - 1) % len(statuses)]
    priority = priorities[(i - 1) % len(priorities)]

    purchase_value = 2500 + (i * 725)
    satisfaction = 3 + (i % 3)

    content = f"""
ENTERPRISE CUSTOMER SUPPORT KNOWLEDGE DOCUMENT

Document Number: {i}
Customer ID: {customer_id}
Support Ticket ID: {ticket_id}

Customer Information:
Customer is registered under customer reference {customer_id}.
Customer department/product category: {department}.
Customer purchase value: INR {purchase_value}.
Customer satisfaction rating: {satisfaction} out of 5.

Support Case:
Ticket reference: {ticket_id}.
Reported issue: {issue}.
Ticket priority: {priority}.
Current ticket status: {status}.

Resolution and Action:
{resolution}

Customer Service Notes:
The support team recorded the issue under ticket {ticket_id}.
The case belongs to the {department} category.
The reported issue was {issue}.
The latest recorded resolution is: {resolution}

Knowledge Base Summary:
This document describes a unique customer support case.
Customer reference: {customer_id}.
Ticket reference: {ticket_id}.
Product category: {department}.
Issue category: {issue}.
Ticket status: {status}.
Purchase amount: INR {purchase_value}.
Satisfaction score: {satisfaction}/5.
"""

    file_name = f"customer_case_{i:03d}.txt"
    file_path = OUTPUT_DIR / file_name
    file_path.write_text(content.strip(), encoding="utf-8")

    documents.append({
        "document_id": i,
        "file_name": file_name,
        "customer_id": customer_id,
        "ticket_id": ticket_id,
        "department": department,
        "issue": issue,
        "status": status,
        "priority": priority,
        "purchase_value": purchase_value,
        "satisfaction": satisfaction
    })

with (OUTPUT_DIR / "customer_knowledge_index.csv").open(
    "w", newline="", encoding="utf-8"
) as file:
    writer = csv.DictWriter(file, fieldnames=documents[0].keys())
    writer.writeheader()
    writer.writerows(documents)

with (OUTPUT_DIR / "customer_knowledge_index.json").open(
    "w", encoding="utf-8"
) as file:
    json.dump(documents, file, indent=4)

print("KNOWLEDGE DOCUMENT GENERATION COMPLETE")
print("Unique TXT documents:", len(documents))
print("CSV index created")
print("JSON index created")
print("Output folder:", OUTPUT_DIR)

assert len(documents) == 60
assert len(set(d["customer_id"] for d in documents)) == 60
assert len(set(d["ticket_id"] for d in documents)) == 60

print("UNIQUENESS VALIDATION PASSED")
