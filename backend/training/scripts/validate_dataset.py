
import json
from pathlib import Path

DATASET_PATH = Path("training/raw/requirements.jsonl")

REQUIRED_TOP_LEVEL = {"task", "input", "output"}
ALLOWED_TASKS = {
    "requirement_generation",
    "planning_generation",
    "design_generation",
    "manager_validation",
}


def validate_dataset():
    if not DATASET_PATH.exists():
        print(f"Dataset not found: {DATASET_PATH}")
        return

    valid_count = 0
    errors = []

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)

                # Check top-level fields
                if not REQUIRED_TOP_LEVEL.issubset(record):
                    raise ValueError("Missing top-level fields")

                # Check task name
                if record["task"] not in ALLOWED_TASKS:
                    raise ValueError(f"Unknown task: {record['task']}")

                # Check input and output
                if not isinstance(record["input"], dict):
                    raise ValueError("Input must be a JSON object")

                if not isinstance(record["output"], dict):
                    raise ValueError("Output must be a JSON object")

                if not record["input"]:
                    raise ValueError("Input cannot be empty")

                if not record["output"]:
                    raise ValueError("Output cannot be empty")

                valid_count += 1

            except (json.JSONDecodeError, ValueError) as error:
                errors.append(f"Line {line_number}: {error}")

    print(f"\nValid records: {valid_count}")
    print(f"Invalid records: {len(errors)}")

    for error in errors:
        print(error)

    if not errors:
        print("\nDataset validation successful!")


if __name__ == "__main__":
    validate_dataset()
