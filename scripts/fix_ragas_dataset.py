
import json
import shutil
from pathlib import Path

DATASET = Path("data/ragas/evaluation_dataset.json")
BACKUP = Path("data/ragas/evaluation_dataset.backup.json")

if not DATASET.exists():
    raise FileNotFoundError(DATASET)

with DATASET.open("r", encoding="utf-8") as file:
    data = json.load(file)

if len(data) != 25:
    raise ValueError(f"Expected 25 questions, found {len(data)}")

# Preserve the original dataset before making changes.
shutil.copy2(DATASET, BACKUP)

corrections = {
    0: (
        "Which customer has ticket TICKET-2001 for a delivery delay?",
        "CUST-1001",
    ),
    1: (
        "What delivery issue was reported by CUST-1001?",
        "The reported issue was delivery delay.",
    ),
    2: (
        "Which ticket belongs to CUST-1001?",
        "TICKET-2001",
    ),
    3: (
        "What department and issue are recorded for CUST-1010?",
        "Department: Networking. Issue: account login problem.",
    ),
    4: (
        "What are the issue, priority, and status for CUST-1025?",
        "Issue: warranty claim. Priority: Low. Status: Resolved.",
    ),
    5: (
        "What department, issue, and status are recorded for CUST-1030?",
        "Department: Networking. Issue: account login problem. Status: In Progress.",
    ),
    6: (
        "Which ticket is associated with CUST-1040?",
        "TICKET-2040",
    ),
    7: (
        "What issue, department, and resolution are recorded for CUST-1047?",
        "Issue: installation issue. Department: Accessories. Resolution: The missing accessory was dispatched separately.",
    ),
    8: (
        "What department, issue, and ticket status are recorded for CUST-1050?",
        "Department: Networking. Issue: account login problem. Status: In Progress.",
    ),
    9: (
        "What issue, department, and ticket status are recorded for CUST-1060?",
        "Issue: account login problem. Department: Networking. Status: Pending.",
    ),
    10: (
        "Which customer has ticket TICKET-2020?",
        "CUST-1020",
    ),
    11: (
        "What issue, ticket, and resolution are recorded for CUST-1005?",
        "Issue: warranty claim. Ticket: TICKET-2005. Resolution: The warranty claim was reviewed and approved.",
    ),
    12: (
        "What issue did CUST-1015 report and what was its resolution?",
        "Issue: warranty claim. Resolution: The warranty claim was reviewed and approved.",
    ),
    13: (
        "What are the ticket ID, issue, and status for CUST-1020?",
        "Ticket: TICKET-2020. Issue: account login problem. Status: Pending.",
    ),
    14: (
        "What are the issue, priority, and ticket status for CUST-1035?",
        "Issue: warranty claim. Priority: High. Status: Escalated.",
    ),
    15: (
        "What problem and satisfaction rating are recorded for CUST-1045?",
        "Issue: warranty claim. Satisfaction rating: 3 out of 5.",
    ),
    16: (
        "What purchase and support information is available for CUST-1055?",
        "Purchase value: INR 42375. Department: Computers. Issue: warranty claim. Priority: High. Status: Escalated. Resolution: The warranty claim was reviewed and approved.",
    ),
    17: (
        "Describe the issue, resolution, and department for CUST-1060.",
        "Issue: account login problem. Resolution: The order details were corrected by customer support. Department: Networking.",
    ),
    18: (
        "What is the recorded purchase value for CUST-1001?",
        "INR 3225",
    ),
    19: (
        "What is the ticket priority for CUST-1025?",
        "Low",
    ),
    20: (
        "What is the satisfaction score for CUST-1047?",
        "5 out of 5",
    ),
    21: (
        "Which department handles the ticket for CUST-1050?",
        "Networking",
    ),
}

for index, (question, ground_truth) in corrections.items():
    data[index]["question"] = question
    data[index]["ground_truth"] = ground_truth

# Preserve the three unanswerable questions.
for index in (22, 23, 24):
    data[index]["ground_truth"] = ""
    data[index]["answerable"] = False
    data[index]["category"] = "unanswerable"

with DATASET.open("w", encoding="utf-8") as file:
    json.dump(data, file, indent=2, ensure_ascii=False)
    file.write("\n")

# Verify the saved dataset.
with DATASET.open("r", encoding="utf-8") as file:
    verified = json.load(file)

assert len(verified) == 25
assert all(item.get("question") for item in verified)
assert all(item.get("ground_truth") for item in verified[:22])
assert all(not item["ground_truth"] for item in verified[22:])

print("CORRECTED DATASET SAVED")
print("BACKUP:", BACKUP)
print("TOTAL QUESTIONS:", len(verified))
print("ANSWERABLE:", sum(x["answerable"] for x in verified))
print("UNANSWERABLE:", sum(not x["answerable"] for x in verified))
print("JSON VALIDATION: PASSED")
