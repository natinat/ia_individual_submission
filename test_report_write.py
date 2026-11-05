# For testing report_write without adding API calls
import json
from report_write import write_report

# Load the previously saved research state
with open("output.txt", "r", encoding="utf-8") as f:
    state = json.load(f)

# Generate report without calling the research pipeline
report = write_report(state)

# Display report
print(report)

# Confirm API usage remains unchanged
print("\nAPI calls:", state["execution"]["api_calls"])
print("Tokens used:", state["execution"]["tokens_used"])