"""Read and normalize startup names from the local financial operations CSV."""

import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_FILE = ROOT / "fabien_hernandez_export_des_operations_financieres.csv"
STARTUP_COLUMN = "Startup"


def clean_names(texts: list[str]) -> list[str]:
    """Normalize startup names and remove empty or duplicate entries."""
    names: list[str] = []
    seen: set[str] = set()
    for text in texts:
        name = re.sub(r"\s+", " ", text).strip()
        key = name.casefold()
        if name and key not in seen:
            names.append(name)
            seen.add(key)
    return names


def read_startup_names() -> list[str]:
    """Read unique startup names from the CSV's Startup column."""
    if not CSV_FILE.is_file():
        raise FileNotFoundError(f"CSV file not found: {CSV_FILE.name}")

    with CSV_FILE.open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file, delimiter=";")
        if not reader.fieldnames:
            raise ValueError("The CSV file is empty or has no header row.")

        reader.fieldnames = [field.strip() for field in reader.fieldnames]
        if STARTUP_COLUMN not in reader.fieldnames:
            raise ValueError(
                f"Required column {STARTUP_COLUMN!r} was not found in "
                f"{CSV_FILE.name}."
            )

        names = [
            row[STARTUP_COLUMN].strip()
            for row in reader
            if row.get(STARTUP_COLUMN) and row[STARTUP_COLUMN].strip()
        ]
    return clean_names(names)
