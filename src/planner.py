"""Goal proposal and confirmation rules.

The planner sets a workload from reported availability, session length and
self-reported confidence. It never claims to know the learner's ability.
"""

from __future__ import annotations

from datetime import date, datetime
import secrets

from .errors import ValidationError
from .prompts import PromptBank
from .taxonomy import FocusCatalogue
from .text import parse_date, utc_now, utc_timestamp


def _as_int(value: object, field: str, minimum: int, maximum: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError("Use a whole number.", field=field)
    if value < minimum or value > maximum:
        raise ValidationError(
            f"Use a value between {minimum} and {maximum}.", field=field
        )
    return value


def validate_editable_goal(payload: dict, config: dict) -> dict:
    limits = config["input"]
    planning = config["planning"]
    title = payload.get("title")
    outcome = payload.get("outcome")
    motivation = payload.get("motivation", "")
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("A goal title is required.", field="title")
    title = title.strip()
    if len(title) > limits["max_title_characters"]:
        raise ValidationError(
            f"Keep the title under {limits['max_title_characters']} characters.",
            field="title",
        )
    if not isinstance(outcome, str) or not outcome.strip():
        raise ValidationError("A success outcome is required.", field="outcome")
    outcome = outcome.strip()
    if len(outcome) > limits["max_outcome_characters"]:
        raise ValidationError(
            f"Keep the outcome under {limits['max_outcome_characters']} characters.",
            field="outcome",
        )
    if not isinstance(motivation, str):
        raise ValidationError("Motivation must be a string.", field="motivation")
    motivation = motivation.strip()[: limits["max_outcome_characters"]]

    available = _as_int(
        payload.get("available_minutes"),
        "available_minutes",
        planning["min_available_minutes"],
        planning["max_available_minutes"],
    )
    session = _as_int(
        payload.get("session_minutes"),
        "session_minutes",
        planning["min_session_minutes"],
        planning["max_session_minutes"],
    )
    if session not in planning["session_minute_options"]:
        raise ValidationError(
            "Choose a session length from the configured options.", field="session_minutes"
        )
    sessions = _as_int(
        payload.get("planned_sessions"),
        "planned_sessions",
        1,
        planning["max_sessions"],
    )
    if sessions * session > available:
        raise ValidationError(
            "The planned sessions exceed the available minutes. Reduce the plan or add time.",
            field="planned_sessions",
        )
    confidence = _as_int(payload.get("confidence"), "confidence", 1, 5)
    week_start = parse_date(payload.get("week_start"), field="week_start")
    return {
        "title": title,
        "outcome": outcome,
        "motivation": motivation,
        "available_minutes": available,
        "session_minutes": session,
        "planned_sessions": sessions,
        "planned_minutes": sessions * session,
        "confidence": confidence,
        "week_start": week_start,
    }


def validate_proposal_input(payload: dict, config: dict) -> dict:
    limits = config["input"]
    planning = config["planning"]
    journal_text = payload.get("journal_text")
    if not isinstance(journal_text, str):
        raise ValidationError("Journal text is required.", field="journal_text")
    journal_text = journal_text.strip()
    if len(journal_text) < limits["min_journal_characters"]:
        raise ValidationError(
            f"Write at least {limits['min_journal_characters']} characters so the reflection has context.",
            field="journal_text",
        )
    if len(journal_text) > limits["max_journal_characters"]:
        raise ValidationError(
            f"Keep the journal entry under {limits['max_journal_characters']} characters.",
            field="journal_text",
        )
    available = _as_int(
        payload.get("available_minutes", planning["default_available_minutes"]),
        "available_minutes",
        planning["min_available_minutes"],
        planning["max_available_minutes"],
    )
    session = _as_int(
        payload.get("session_minutes", 25),
        "session_minutes",
        planning["min_session_minutes"],
        planning["max_session_minutes"],
    )
    if session not in planning["session_minute_options"]:
        raise ValidationError(
            "Choose a session length from the configured options.", field="session_minutes"
        )
    confidence = _as_int(payload.get("confidence", 3), "confidence", 1, 5)
    week_start = parse_date(
        payload.get("week_start", date.today().isoformat()), field="week_start"
    )
    title = payload.get("title", "")
    motivation = payload.get("motivation", "")
    if not isinstance(title, str):
        raise ValidationError("Title must be a string.", field="title")
    if len(title.strip()) > limits["max_title_characters"]:
        raise ValidationError(
            f"Keep the title under {limits['max_title_characters']} characters.",
            field="title",
        )
    if not isinstance(motivation, str):
        raise ValidationError("Motivation must be a string.", field="motivation")
    focus = payload.get("focus_area_id")
    if focus is not None and (not isinstance(focus, str) or not focus.strip()):
        raise ValidationError(
            "Choose a focus area from the catalogue.", field="focus_area_id"
        )
    return {
        "journal_text": journal_text,
        "available_minutes": available,
        "session_minutes": session,
        "confidence": confidence,
        "week_start": week_start,
        "title": title.strip(),
        "motivation": motivation.strip()[: limits["max_outcome_characters"]],
        "focus_area_id": focus.strip() if isinstance(focus, str) else None,
    }


def build_proposal(
    *,
    config: dict,
    catalogue: FocusCatalogue,
    prompt_bank: PromptBank,
    payload: dict,
    journal: dict,
    now: datetime | None = None,
) -> dict:
    planning = config["planning"]
    available = payload["available_minutes"]
    session = payload["session_minutes"]
    confidence = payload["confidence"]

    requested_focus = payload.get("focus_area_id")
    suggested_id = journal.get("focus_area_id")
    focus_id = requested_focus or suggested_id
    if not focus_id:
        raise ValidationError(
            "The journal did not point to one clear focus area. Choose one to confirm.",
            field="focus_area_id",
        )
    area = catalogue.area(focus_id)
    focus_source = "user_selected" if requested_focus else "journal_cue"

    capacity = available // session
    if capacity < 1:
        raise ValidationError(
            "The available time is shorter than one session. Add time or choose a shorter session.",
            field="available_minutes",
        )
    buffer_sessions = int((available * float(planning["buffer_ratio"])) // session)
    cap = int(planning["confidence_caps"][str(confidence)])
    sessions = max(1, min(capacity, buffer_sessions, cap, planning["max_sessions"]))
    planned_minutes = sessions * session
    buffer_minutes = available - planned_minutes

    assumptions = [
        f"The plan uses {planned_minutes} of your reported {available} available minutes.",
        f"It leaves {buffer_minutes} minutes unplanned so the week has room for normal life.",
        "The workload is based only on what you reported in this session.",
    ]
    if sessions < capacity:
        if cap <= capacity and cap < capacity:
            assumptions.append(
                f"Because you reported confidence {confidence}/5, the proposal caps the week at {sessions} sessions."
            )
        elif buffer_sessions < capacity:
            assumptions.append(
                "The plan deliberately keeps part of the available time free."
            )
    if confidence <= 2:
        assumptions.append(
            "Low self-reported confidence is treated as a reason to start smaller, not as a judgement about ability."
        )

    title = payload.get("title") or f"{area['name']}: {sessions} focused sessions"
    outcome = (
        payload.get("motivation")
        or f"Complete the planned sessions and record what helped or got in the way."
    )
    criteria = [
        f"Complete {sessions} session{'s' if sessions != 1 else ''} of {session} minutes ({planned_minutes} minutes total).",
        "Log a check-in after each session, including a partial session.",
        "Write one sentence at the end of the week about what helped or got in the way.",
    ]
    prompts = prompt_bank.select(
        focus_area_id=focus_id,
        barrier_ids=[barrier["id"] for barrier in journal["barriers"]],
        confidence=confidence,
        phases=["plan"],
        limit=3,
    )
    proposal_id = (
        "PROP-" + (now or utc_now()).strftime("%Y%m%d-%H%M%S") + "-"
        + secrets.token_hex(3).upper()
    )
    return {
        "proposal_id": proposal_id,
        "created_at": utc_timestamp(now),
        "week_start": payload["week_start"].isoformat(),
        "goal": {
            "title": title,
            "focus_area_id": focus_id,
            "focus_area_name": area["name"],
            "focus_source": focus_source,
            "focus_confidence": journal["focus_confidence"],
            "outcome": outcome,
            "motivation": payload.get("motivation", ""),
            "success_criteria": criteria,
            "planned_sessions": sessions,
            "session_minutes": session,
            "planned_minutes": planned_minutes,
            "available_minutes": available,
            "confidence": confidence,
            "week_start": payload["week_start"].isoformat(),
            "status": "proposed",
        },
        "journal": journal,
        "planning": {
            "capacity_sessions": capacity,
            "confidence_cap_sessions": cap,
            "buffer_sessions": buffer_sessions,
            "buffer_minutes": buffer_minutes,
            "assumptions": assumptions,
        },
        "prompts": prompts,
        "requires_confirmation": True,
        "disclaimer": (
            "This proposal is a schedule based on self-reported time and confidence. "
            "It is not an assessment of your ability."
        ),
    }


def build_success_criteria(planned_sessions: int, session_minutes: int) -> list[str]:
    total = planned_sessions * session_minutes
    return [
        f"Complete {planned_sessions} session{'s' if planned_sessions != 1 else ''} of {session_minutes} minutes ({total} minutes total).",
        "Log a check-in after each session, including a partial session.",
        "Write one sentence at the end of the week about what helped or got in the way.",
    ]
