import re
from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

VALID_GROUPS = {
    "group-1",
    "group-2",
    "group-3",
    "group-4",
}


def valid_date(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False

    try:
        date.fromisoformat(value)
    except ValueError:
        return False

    return True


def clean_data(raw):
    data = raw.copy()

    for column in ("record_id", "observed_at", "group", "x", "y"):
        data[column] = data[column].fillna("").astype(str).str.strip()

    missing_y = data["y"].isin(["", "—"])

    x = pd.to_numeric(
        data["x"].str.replace(",", ".", regex=False),
        errors="coerce",
    )

    y = pd.to_numeric(
        data["y"].str.replace(",", ".", regex=False),
        errors="coerce",
    )

    reasons = pd.Series("", index=data.index, dtype="object")

    checks = [
        (data["record_id"].eq(""), "Відсутній ID"),
        (
            ~data["observed_at"].map(valid_date),
            "Некоректна дата",
        ),
        (
            ~data["group"].isin(VALID_GROUPS),
            "Некоректна група",
        ),
        (
            ~np.isfinite(x) | x.lt(0),
            "Некоректне значення x",
        ),
        (
            ~missing_y & (~np.isfinite(y) | y.lt(0)),
            "Некоректне значення y",
        ),
    ]

    for mask, reason in checks:
        reasons.loc[mask & reasons.eq("")] = reason

    rejected = raw.loc[reasons.ne("")].copy()
    rejected["reason"] = reasons.loc[reasons.ne("")]

    clean = data.loc[reasons.eq("")].copy()

    clean["x"] = x.loc[clean.index].astype(float)
    clean["y"] = y.loc[clean.index].astype(float)

    clean["observed_at"] = pd.to_datetime(
        clean["observed_at"],
        format="%Y-%m-%d",
    )

    duplicate_count = int(clean.duplicated(subset=["record_id"]).sum())

    clean = clean.drop_duplicates(
        subset=["record_id"],
        keep="first",
    ).reset_index(drop=True)

    quality = {
        "raw_count": len(raw),
        "rejected_count": len(rejected),
        "duplicate_count": duplicate_count,
        "clean_count": len(clean),
        "missing_y_count": int(clean["y"].isna().sum()),
    }

    if quality["raw_count"] != (
        quality["rejected_count"] + quality["duplicate_count"] + quality["clean_count"]
    ):
        raise ValueError("Порушено баланс записів")

    return clean, rejected, quality


def group_summary(clean, threshold):

    summary = clean.groupby("group").agg(
        rows=("y", "size"),
        known_y=("y", "count"),
        mean_y=("y", "mean"),
        median_y=("y", "median"),
        above_count=("y", lambda values: (values >= threshold).sum()),
    )

    summary["missing_y"] = summary["rows"] - summary["known_y"]

    summary = summary[
        [
            "rows",
            "known_y",
            "missing_y",
            "mean_y",
            "median_y",
            "above_count",
        ]
    ]

    return summary.reset_index().sort_values("group")


def numpy_summary(clean):

    values = clean["y"].dropna().to_numpy(dtype=float)

    if values.size == 0:
        return {
            "mean_y": None,
            "std_y": None,
        }

    if not np.isfinite(values).all():
        raise ValueError("Масив містить некоректні числа")

    mean_y = float(np.mean(values))
    std_y = float(np.std(values, ddof=0))

    if not np.isfinite([mean_y, std_y]).all():
        raise ValueError("Помилка статистичних обчислень")

    return {
        "mean_y": mean_y,
        "std_y": std_y,
    }


def calculate_correlation(data):

    pairs = data[["x", "y"]].dropna()

    count = len(pairs)

    if count < 3:
        return {
            "pairs": count,
            "r": None,
            "status": "insufficient_data",
        }

    if pairs["x"].nunique() == 1 or pairs["y"].nunique() == 1:
        return {
            "pairs": count,
            "r": None,
            "status": "constant_input",
        }

    result = pearsonr(pairs["x"], pairs["y"])

    r = float(result.statistic)

    if not np.isfinite(r):
        raise ValueError("Некоректний коефіцієнт кореляції")

    return {
        "pairs": count,
        "r": r,
        "status": "ok",
    }


def correlation_summary(clean):

    overall = calculate_correlation(clean)

    by_group = {}

    for group, data in clean.groupby("group"):
        by_group[group] = calculate_correlation(data)

    return {
        "overall": overall,
        "by_group": by_group,
    }
