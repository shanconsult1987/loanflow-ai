
from pathlib import Path
import sys

report_path = Path(".agent-work/review.md")

required_sections = [
    "# Code Review",
    "## Functional review",
    "## Bias and fairness evaluation",
    "## Missing evidence",
    "## Recommended actions",
    "## Final evaluation",
]

if not report_path.exists():
    print("ERROR: Reviewer report was not created.")
    sys.exit(1)

report = report_path.read_text(encoding="utf-8")

missing_sections = [
    section for section in required_sections
    if section not in report
]

if missing_sections:
    print("ERROR: Missing report sections:")
    for section in missing_sections:
        print(f"- {section}")
    sys.exit(1)

status_lines = [
    line.strip()
    for line in report.splitlines()
    if line.strip().startswith("BIAS_STATUS:")
]

if len(status_lines) != 1:
    print("ERROR: Exactly one BIAS_STATUS line is required.")
    sys.exit(1)

status = status_lines[0]

if status == "BIAS_STATUS: PASS":
    print("Bias code-review evaluation: PASS")
    sys.exit(0)

if status == "BIAS_STATUS: REVIEW_REQUIRED":
    print("Bias evaluation requires human review.")
    sys.exit(1)

print(f"ERROR: Invalid evaluation status: {status}")
sys.exit(1)
