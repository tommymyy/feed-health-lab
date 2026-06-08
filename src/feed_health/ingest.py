"""CSV loading, validation, and normalisation for feed records."""

import csv
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

# ── Constants ──────────────────────────────────────────────────────────────

REQUIRED_FIELDS = [
    "id",
    "platform",
    "timestamp",
    "title",
    "user_action",
    "source_mode",
]

OPTIONAL_FIELDS = [
    "url",
    "creator",
    "user_note",
    "user_mood",
    "watch_or_read_duration",
]

ALL_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS

VALID_PLATFORMS = {
    "tiktok",
    "youtube",
    "instagram",
    "x",
    "twitter",  # normalise to x
    "reddit",
    "substack",
    "other",
}

VALID_ACTIONS = {
    "watched",
    "liked",
    "saved",
    "shared",
    "searched",
    "ignored",
    "manually_logged",
}

VALID_SOURCE_MODES = {
    "passive_feed",
    "active_search",
    "subscription",
    "friend_share",
    "external_link",
}


# ── Helpers ────────────────────────────────────────────────────────────────

def _normalise_platform(raw: str) -> str:
    """Normalise platform names to canonical form."""
    if not isinstance(raw, str):
        return "other"
    v = raw.strip().lower()
    if v == "twitter":
        return "x"
    return v if v in VALID_PLATFORMS else "other"


def _normalise_action(raw: str) -> str:
    if not isinstance(raw, str):
        return "manually_logged"
    v = raw.strip().lower()
    return v if v in VALID_ACTIONS else "manually_logged"


def _normalise_source_mode(raw: str) -> str:
    if not isinstance(raw, str):
        return "passive_feed"
    v = raw.strip().lower()
    return v if v in VALID_SOURCE_MODES else "passive_feed"


def _parse_timestamp(raw) -> Optional[datetime]:
    """Try multiple common formats. Returns datetime or None."""
    if isinstance(raw, datetime):
        return raw
    if not isinstance(raw, str) or not raw.strip():
        return None
    raw = raw.strip()
    formats = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M",
        "%m/%d/%Y %H:%M",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    # Last resort: pandas
    try:
        return pd.to_datetime(raw).to_pydatetime()
    except Exception:
        return None


def _parse_duration(raw) -> Optional[int]:
    """Parse seconds from string or numeric."""
    if raw is None:
        return None
    try:
        return int(float(raw))
    except (ValueError, TypeError):
        return None


# ── Main API ───────────────────────────────────────────────────────────────

def validate_schema(df: pd.DataFrame) -> list[str]:
    """Check required fields exist. Returns list of missing fields."""
    missing = [f for f in REQUIRED_FIELDS if f not in df.columns]
    return missing


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a feed CSV, validate, normalise, and return a clean DataFrame.

    Raises ValueError if required fields are missing or the file is empty.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")

    df = pd.read_csv(path)

    # Validate
    missing = validate_schema(df)
    if missing:
        raise ValueError(
            f"Missing required fields: {missing}. "
            f"Required: {REQUIRED_FIELDS}"
        )

    if len(df) == 0:
        raise ValueError("CSV is empty — need at least one feed item.")

    # Normalise
    df["platform"] = df["platform"].apply(_normalise_platform)
    df["user_action"] = df["user_action"].apply(_normalise_action)
    df["source_mode"] = df["source_mode"].apply(_normalise_source_mode)
    df["timestamp"] = df["timestamp"].apply(_parse_timestamp)

    # Drop rows with unparseable timestamps
    bad_ts = df["timestamp"].isna().sum()
    if bad_ts > 0:
        print(f"  [ingest] Dropping {bad_ts} row(s) with unparseable timestamp.")
        df = df.dropna(subset=["timestamp"])

    # Parse optional duration
    if "watch_or_read_duration" in df.columns:
        df["watch_or_read_duration"] = df["watch_or_read_duration"].apply(_parse_duration)

    # Ensure id is string
    df["id"] = df["id"].astype(str)

    # Add derived columns
    df["date"] = df["timestamp"].dt.date
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.day_name()
    df["is_passive"] = df["source_mode"] == "passive_feed"

    print(f"  [ingest] Loaded {len(df)} items across {df['platform'].nunique()} platforms.")
    return df


def summarise(df: pd.DataFrame) -> dict:
    """Return a quick summary dict for the observation window."""
    return {
        "total_items": len(df),
        "date_start": df["timestamp"].min().isoformat(),
        "date_end": df["timestamp"].max().isoformat(),
        "days_span": (df["timestamp"].max() - df["timestamp"].min()).days,
        "platforms": df["platform"].value_counts().to_dict(),
        "actions": df["user_action"].value_counts().to_dict(),
        "source_modes": df["source_mode"].value_counts().to_dict(),
    }
