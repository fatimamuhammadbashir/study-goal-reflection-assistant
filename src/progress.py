"""Progress summaries and next-action rules.

Every figure comes from self-reported check-ins. The module deliberately
withholds trend language until there is more than one data point.
"""

from __future__ import annotations

from datetime import date, datetime

from .taxonomy import FocusCatalogue
from .text import utc_now


def summarise(goal: dict, now: datetime | None = None) -> dict:
    current = now or utc_now()
    today = current.date()
    week_start = date.fromisoformat(goal["week_start"])
    elapsed_days = max(0, min(7, (today - week_start).days + 1))
    days_remaining = max(0, 7 - elapsed_days)
    checkins = goal.get("checkins", [])
    sessions_logged = sum(item.get("sessions", 0) for item in checkins)
    minutes_logged = sum(item.get("minutes", 0) for item in checkins)
    planned_sessions = goal["planned_sessions"]
    planned_minutes = goal["planned_minutes"]
    completion_percent = min(
        100, round(sessions_logged / planned_sessions * 100)
    ) if planned_sessions else 0
    expected_sessions = round(planned_sessions * (elapsed_days / 7), 1)
    confidences = [
        item["confidence_after"]
        for item in checkins
        if isinstance(item.get("confidence_after"), int)
    ]
    average_confidence = (
        round(sum(confidences) / len(confidences), 1) if len(confidences) >= 2 else None
    )
    latest_confidence = confidences[-1] if confidences else None
    change = (
        latest_confidence - confidences[0] if len(confidences) >= 2 else None
    )

    if goal.get("status") == "completed" or sessions_logged >= planned_sessions:
        trend = "complete"
    elif len(checkins) == 0:
        trend = "not_enough_data"
    elif len(checkins) == 1:
        trend = "single_checkin"
    elif days_remaining == 0:
        trend = "behind"
    elif sessions_logged >= expected_sessions + 0.5:
        trend = "ahead"
    elif sessions_logged >= expected_sessions - 0.25:
        trend = "on_track"
    elif sessions_logged >= expected_sessions - 1:
        trend = "slightly_behind"
    else:
        trend = "behind"

    observations = [
        f"{sessions_logged} of {planned_sessions} planned sessions logged from {len(checkins)} self-reported check-in{'s' if len(checkins) != 1 else ''}.",
        f"{minutes_logged} of {planned_minutes} planned minutes logged.",
        f"Day {elapsed_days} of the 7-day plan; {days_remaining} day{'s' if days_remaining != 1 else ''} remain.",
    ]
    if average_confidence is None:
        observations.append(
            "Confidence trend withheld: at least two check-ins are needed."
        )
    else:
        observations.append(
            f"Self-reported confidence: {latest_confidence}/5 latest, {average_confidence}/5 average."
        )
    if len(checkins) == 1:
        observations.append(
            "One check-in is not a pattern; the trend stays descriptive."
        )

    data_status = (
        "none"
        if not checkins
        else "single_checkin"
        if len(checkins) == 1
        else "enough_for_pattern"
    )
    return {
        "goal_id": goal["goal_id"],
        "week_start": goal["week_start"],
        "status": goal.get("status", "active"),
        "checkin_count": len(checkins),
        "sessions_logged": sessions_logged,
        "minutes_logged": minutes_logged,
        "planned_sessions": planned_sessions,
        "planned_minutes": planned_minutes,
        "sessions_remaining": max(0, planned_sessions - sessions_logged),
        "completion_percent": completion_percent,
        "days_elapsed": elapsed_days,
        "days_remaining": days_remaining,
        "expected_sessions_by_today": expected_sessions,
        "latest_confidence": latest_confidence,
        "average_confidence": average_confidence,
        "confidence_change": change,
        "data_status": data_status,
        "trend": trend,
        "observations": observations,
        "ability_inference": False,
        "disclaimer": (
            "Progress uses only the check-ins you chose to record. It does not "
            "measure ability, effort, intelligence or future performance."
        ),
    }


def next_action(
    goal: dict,
    summary: dict,
    catalogue: FocusCatalogue,
) -> dict:
    area = catalogue.area(goal["focus_area_id"])
    strategy = area["strategies"][0]
    sessions = summary["sessions_logged"]
    planned = summary["planned_sessions"]
    remaining = summary["sessions_remaining"]
    minutes = goal["session_minutes"]
    latest = summary["latest_confidence"]

    if summary["trend"] == "complete":
        return _action(
            "close_week",
            "Write the end-of-week reflection before setting another goal.",
            "The planned session count has been met. More sessions are optional, not required.",
            minutes=0,
            based_on={"sessions_logged": sessions, "planned_sessions": planned},
        )
    if summary["checkin_count"] == 0:
        return _action(
            "start_with_one_checkin",
            f"Schedule one {minutes}-minute session and log a check-in straight after it.",
            "No check-ins exist yet, so there is no evidence to compare the plan against.",
            minutes=minutes,
            based_on={"checkins": 0},
        )
    if latest is not None and latest <= 2:
        warmup = min(15, max(10, minutes // 2))
        return _action(
            "low_confidence_warmup",
            f"Use a {warmup}-minute warm-up: {strategy}",
            f"Your latest self-reported confidence was {latest}/5. Start with a smaller, concrete step rather than adding workload.",
            minutes=warmup,
            based_on={"latest_confidence": latest, "sessions_logged": sessions},
        )
    if summary["trend"] == "behind":
        shorter = max(10, minutes - 10)
        return _action(
            "reduce_next_session",
            f"Make the next session {shorter} minutes and count a partial session.",
            f"{sessions} of {planned} sessions are logged by day {summary['days_elapsed']}. Reducing the next step is more useful than trying to catch up in one block.",
            minutes=shorter,
            based_on={
                "sessions_logged": sessions,
                "expected_sessions_by_today": summary["expected_sessions_by_today"],
            },
        )
    if summary["trend"] == "slightly_behind":
        return _action(
            "allow_partial_session",
            f"Log the next {minutes}-minute session even if you only complete half.",
            "The plan is close to pace. Recording a partial session preserves useful evidence.",
            minutes=minutes,
            based_on={"sessions_logged": sessions, "checkins": summary["checkin_count"]},
        )
    if summary["trend"] == "ahead":
        return _action(
            "protect_buffer",
            f"Keep the next session at {minutes} minutes and do not add extra sessions yet.",
            "You are ahead of the expected pace. The unplanned buffer should stay available for normal life.",
            minutes=minutes,
            based_on={"sessions_logged": sessions, "days_remaining": summary["days_remaining"]},
        )
    if summary["trend"] == "on_track":
        return _action(
            "continue_plan",
            f"Keep the next session at {minutes} minutes and log it immediately.",
            "Logged sessions are in line with the expected pace for this point in the week.",
            minutes=minutes,
            based_on={
                "sessions_logged": sessions,
                "expected_sessions_by_today": summary["expected_sessions_by_today"],
            },
        )
    return _action(
        "review_remaining_sessions",
        f"Choose one remaining session and make it concrete: {strategy}",
        "There is not enough check-in data for a reliable pace comparison, so keep the next action small.",
        minutes=minutes,
        based_on={"checkins": summary["checkin_count"], "remaining": remaining},
    )


def _action(
    rule_id: str,
    action: str,
    rationale: str,
    *,
    minutes: int,
    based_on: dict,
) -> dict:
    return {
        "rule_id": rule_id,
        "action": action,
        "rationale": rationale,
        "minutes": minutes,
        "based_on": based_on,
        "disclaimer": (
            "This is a scheduling suggestion based on self-reported check-ins, "
            "not a judgement of ability."
        ),
    }
