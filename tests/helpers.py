"""Shared test helpers."""

from __future__ import annotations

from datetime import datetime, timezone

from src.service import build_service

NOW = datetime(2026, 12, 4, 18, 0, tzinfo=timezone.utc)
WEEK_START = "2026-11-30"
JOURNAL = (
    "I have a biology exam next Friday and I keep rereading the same chapter "
    "without knowing whether anything is sticking. I have about three hours "
    "across the week, mostly in the evening, and I feel behind. I think I need "
    "to test myself instead of just highlighting notes, but I am not sure where "
    "to start."
)


def clean_payload(**overrides) -> dict:
    payload = {
        "journal_text": JOURNAL,
        "available_minutes": 180,
        "session_minutes": 25,
        "confidence": 2,
        "week_start": WEEK_START,
        "title": "",
        "motivation": "I want to know which topics I can explain.",
    }
    payload.update(overrides)
    return payload


def make_service(temporary: str):
    return build_service(store_root=temporary)


def confirm_goal(service, **overrides):
    payload = clean_payload(**overrides)
    proposal = service.propose(payload, now=NOW)
    draft = proposal["goal"]
    confirm_payload = {
        **payload,
        "title": draft["title"],
        "outcome": draft["outcome"],
        "planned_sessions": draft["planned_sessions"],
        "focus_area_id": draft["focus_area_id"],
    }
    return service.confirm(confirm_payload, now=NOW), proposal
