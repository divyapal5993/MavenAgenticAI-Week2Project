"""File parsing, validation, and employee-level metrics for the tracker."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Tuple

import pandas as pd

REQUIRED_COLUMNS = [
    "Employee",
    "WorkProfile",
    "TrainingModule",
    "CompletionStatus",
    "Score",
]

STATUS_ORDER = ["Completed", "In Progress", "Not Started"]


def _read_delimited(raw: bytes) -> pd.DataFrame:
    """Read a CSV while being tolerant of common text encodings."""
    last_error = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return pd.read_csv(BytesIO(raw), encoding=encoding)
        except UnicodeDecodeError as error:
            last_error = error
    raise ValueError("The CSV file could not be decoded.") from last_error


def _load_training_bytes(raw: bytes, filename: str) -> pd.DataFrame:
    """Load supported bytes and unpack comma-delimited data stored in one Excel cell."""
    filename = filename.lower()
    if filename.endswith(".csv"):
        dataframe = _read_delimited(raw)
    elif filename.endswith((".xlsx", ".xls")):
        dataframe = pd.read_excel(BytesIO(raw))
    else:
        raise ValueError("Please upload a CSV, XLSX, or XLS file.")

    # The supplied template is an Excel sheet whose sole column contains CSV data.
    if len(dataframe.columns) == 1 and isinstance(dataframe.columns[0], str):
        first_column = dataframe.columns[0]
        if "," in first_column:
            csv_text = first_column + "\n" + "\n".join(
                dataframe.iloc[:, 0].dropna().astype(str)
            )
            dataframe = pd.read_csv(BytesIO(csv_text.encode("utf-8")))

    dataframe.columns = [str(column).strip() for column in dataframe.columns]
    return dataframe


def load_training_file(uploaded_file) -> pd.DataFrame:
    """Load an uploaded CSV/XLS/XLSX file."""
    return _load_training_bytes(uploaded_file.getvalue(), uploaded_file.name)


def load_training_path(path: str | Path) -> pd.DataFrame:
    """Load a repository-local CSV/XLS/XLSX file."""
    file_path = Path(path)
    return _load_training_bytes(file_path.read_bytes(), file_path.name)


def validate_and_clean(dataframe: pd.DataFrame) -> Tuple[pd.DataFrame, list[str]]:
    """Normalize values and return usable data plus non-blocking validation notes."""
    missing = [column for column in REQUIRED_COLUMNS if column not in dataframe.columns]
    if missing:
        raise ValueError("Missing required column(s): " + ", ".join(missing))

    cleaned = dataframe[REQUIRED_COLUMNS].copy()
    notes: list[str] = []

    for column in REQUIRED_COLUMNS[:-1]:
        cleaned[column] = cleaned[column].fillna("").astype(str).str.strip()

    cleaned["Score"] = pd.to_numeric(cleaned["Score"], errors="coerce")
    cleaned.loc[~cleaned["Score"].between(0, 100), "Score"] = pd.NA

    status_lookup = {
        "completed": "Completed",
        "in progress": "In Progress",
        "in-progress": "In Progress",
        "not started": "Not Started",
        "not-started": "Not Started",
    }
    cleaned["CompletionStatus"] = cleaned["CompletionStatus"].str.lower().map(status_lookup).fillna(
        cleaned["CompletionStatus"]
    )

    blank_required = cleaned[["Employee", "WorkProfile", "TrainingModule", "CompletionStatus"]].eq("").any(axis=1)
    if blank_required.any():
        notes.append(f"{blank_required.sum()} row(s) with blank required values were excluded.")
        cleaned = cleaned.loc[~blank_required].copy()
    if cleaned["Score"].isna().any():
        notes.append(f"{cleaned['Score'].isna().sum()} training record(s) have no valid score (0–100).")
    invalid_status = ~cleaned["CompletionStatus"].isin(STATUS_ORDER)
    if invalid_status.any():
        notes.append(
            f"{invalid_status.sum()} row(s) use an unrecognised completion status and are shown as Other."
        )
        cleaned.loc[invalid_status, "CompletionStatus"] = "Other"

    return cleaned, notes


def employee_summary(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Calculate one summary record per employee."""
    grouped = dataframe.groupby(["Employee", "WorkProfile"], as_index=False).agg(
        TrainingCount=("TrainingModule", "count"),
        AverageScore=("Score", "mean"),
        Completed=("CompletionStatus", lambda values: (values == "Completed").sum()),
        InProgress=("CompletionStatus", lambda values: (values == "In Progress").sum()),
        NotStarted=("CompletionStatus", lambda values: (values == "Not Started").sum()),
    )
    grouped["CompletionRate"] = (grouped["Completed"] / grouped["TrainingCount"] * 100).round(0)
    grouped["AverageScore"] = grouped["AverageScore"].round(1)
    return grouped
