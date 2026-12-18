"""Clock helper. JOBHUNT_TODAY freezes 'today' for reproducible demos."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone


def now_utc() -> datetime:
    """Return aware UTC now, or a frozen instant when JOBHUNT_TODAY is set.

    JOBHUNT_TODAY accepts YYYY-MM-DD or a full ISO-8601 timestamp.
    A date alone is read as 12:00:00Z so weekday math stays stable.
    """
    raw = os.environ.get("JOBHUNT_TODAY", "").strip()
    if not raw:
        return datetime.now(timezone.utc)
    if len(raw) == 10:
        return datetime.strptime(raw, "%Y-%m-%d").replace(tzinfo=timezone.utc, hour=12)
    text = raw.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def iso(moment: datetime | None = None) -> str:
    moment = moment or now_utc()
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: str) -> datetime:
    text = value.strip().replace("Z", "+00:00")
    if len(text) == 10:
        return datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def seven_days_ago() -> datetime:
    return now_utc() - timedelta(days=7)
