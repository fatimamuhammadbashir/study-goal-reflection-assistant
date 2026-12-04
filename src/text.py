"""Small text, identifier and time helpers."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone

_SPACE_RE = re.compile(r"\s+")
_NON_WORD_RE = re.compile(r"[^a-z0-9]+")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def normalise(value: str) -> str:
    """Lowercase and collapse punctuation for deterministic matching."""
    lowered = value.casefold().replace("’", "'").replace("–", "-").replace("—", "-")
    spaced = _NON_WORD_RE.sub(" ", lowered)
    return _SPACE_RE.sub(" ", spaced).strip()


def contains_phrase(text: str, phrase: str) -> bool:
    needle = normalise(phrase)
    return bool(needle) and f" {needle} " in f" {normalise(text)} "


def tokens(value: str) -> set[str]:
    return set(normalise(value).split())


def split_sentences(value: str) -> list[str]:
    return [item.strip() for item in _SENTENCE_RE.split(value) if item.strip()]


def truncate(value: str, limit: int) -> str:
    compact = _SPACE_RE.sub(" ", value).strip()
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_timestamp(value: datetime | None = None) -> str:
    current = value or utc_now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_date(value: str, *, field: str = "date") -> date:
    from .errors import ValidationError

    if not isinstance(value, str) or not value.strip():
        raise ValidationError("A date is required.", field=field)
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ValidationError(
            "Use an ISO date such as 2026-12-07.", field=field
        ) from None


def format_date(value: date) -> str:
    return value.isoformat()
