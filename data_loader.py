import os
import pandas as pd
from datetime import date


def load_records(filepath: str) -> list[dict]:
    if filepath.endswith(".csv"):
        df = pd.read_csv(filepath)
    else:
        df = pd.read_excel(filepath)

    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df["due_date"] = pd.to_datetime(df["due_date"])
    today = pd.Timestamp(date.today())
    df["days_overdue"] = (today - df["due_date"]).dt.days
    df = df[df["days_overdue"] > 0].copy()
    return df.to_dict(orient="records")


def determine_stage(days_overdue: int, follow_up_count: int) -> int:
    if days_overdue > 30:
        return 5
    elif days_overdue >= 22:
        return 4
    elif days_overdue >= 15:
        return 3
    elif days_overdue >= 8:
        return 2
    else:
        return 1


def get_sample_data() -> list[dict]:
    csv_path = os.path.join(os.path.dirname(__file__), "sample_invoices.csv")
    return load_records(csv_path)
