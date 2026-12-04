"""Application service for Study Lantern."""

from __future__ import annotations

import copy
import json
import secrets
from datetime import date, datetime
from pathlib import Path

from . import APP_NAME, SERVICE_NAME, __version__
from .config import PROJECT_ROOT, load_config
from .errors import NotFoundError, ValidationError
from .journal import analyse_journal
from .planner import build_proposal, build_success_criteria, validate_editable_goal, validate_proposal_input
from .progress import next_action, summarise
from .prompts import load_prompts
from .storage import GOAL_ID_RE, GoalStore
from .taxonomy import load_catalogue
from .text import parse_date, utc_now, utc_timestamp

DEFAULT_SAMPLES_PATH = PROJECT_ROOT / "data" / "sample_journals.json"


class ReflectionService:
    def __init__(
        self,
        config: dict,
        catalogue,
        prompt_bank,
        store: GoalStore,
        *,
        samples: list[dict] | None = None,
    ) -> None:
        self.config = config
        self.catalogue = catalogue
        self.prompt_bank = prompt_bank
        self.store = store
        self.samples = samples or []

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def health(self) -> dict:
        goals = self.store.list_goals(limit=500)
        return {
            "status": "ok",
            "service": SERVICE_NAME,
            "app": APP_NAME,
            "version": __version__,
            "goal_count": len(goals),
            "active_goals": sum(1 for goal in goals if goal.get("status") == "active"),
            "completed_goals": sum(
                1 for goal in goals if goal.get("status") == "completed"
            ),
            "checkin_count": self.store.count_checkins(),
        }

    def meta(self) -> dict:
        health = self.health()
        planning = self.config["planning"]
        return {
            "service": SERVICE_NAME,
            "app": APP_NAME,
            "version": __version__,
            "schema_version": "1.0",
            "input": dict(self.config["input"]),
            "planning": {
                "min_available_minutes": planning["min_available_minutes"],
                "max_available_minutes": planning["max_available_minutes"],
                "default_available_minutes": planning["default_available_minutes"],
                "min_session_minutes": planning["min_session_minutes"],
                "max_session_minutes": planning["max_session_minutes"],
                "session_minute_options": list(planning["session_minute_options"]),
                "max_sessions": planning["max_sessions"],
                "max_prompts": planning["max_prompts"],
                "confidence_caps": dict(planning["confidence_caps"]),
            },
            "focus_areas": self.catalogue.public_areas(),
            "samples": [self._public_sample(sample) for sample in self.samples],
            "prompt_count": len(self.prompt_bank.prompts),
            "counts": {
                "goals": health["goal_count"],
                "active_goals": health["active_goals"],
                "completed_goals": health["completed_goals"],
                "checkins": health["checkin_count"],
            },
            "guardrails": {
                "ability_inference": False,
                "raw_journal_stored": False,
                "checkins_are_self_reported": True,
                "trend_requires_two_checkins": True,
            },
        }

    def list_samples(self) -> list[dict]:
        return [self._public_sample(sample) for sample in self.samples]

    # ------------------------------------------------------------------
    # Proposals and goals
    # ------------------------------------------------------------------

    def propose(self, payload: dict, now: datetime | None = None) -> dict:
        validated = validate_proposal_input(payload, self.config)
        journal = analyse_journal(validated["journal_text"], self.catalogue)
        return build_proposal(
            config=self.config,
            catalogue=self.catalogue,
            prompt_bank=self.prompt_bank,
            payload=validated,
            journal=journal,
            now=now,
        )

    def confirm(self, payload: dict, now: datetime | None = None) -> dict:
        validated = validate_proposal_input(payload, self.config)
        editable = validate_editable_goal(payload, self.config)
        journal = analyse_journal(validated["journal_text"], self.catalogue)
        focus_id = validated.get("focus_area_id") or journal.get("focus_area_id")
        if not focus_id:
            raise ValidationError(
                "Choose a focus area before confirming the goal.",
                field="focus_area_id",
            )
        area = self.catalogue.area(focus_id)
        now = utc_now()
        goal_id = f"GOAL-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3).upper()}"
        session = editable["session_minutes"]
        sessions = editable["planned_sessions"]
        planned_minutes = sessions * session
        buffer_minutes = editable["available_minutes"] - planned_minutes
        assumptions = [
            f"Planned {planned_minutes} of {editable['available_minutes']} reported minutes, leaving {buffer_minutes} minutes unplanned.",
            f"Self-reported confidence {editable['confidence']}/5 was used to size the plan, not to judge ability.",
            "The raw journal entry and its selected sentences were not stored; only matched terms, counts and barriers were kept.",
        ]
        goal = {
            "schema_version": "1.0",
            "goal_id": goal_id,
            "created_at": utc_timestamp(now),
            "updated_at": utc_timestamp(now),
            "status": "active",
            "week_start": editable["week_start"].isoformat(),
            "focus_area_id": focus_id,
            "focus_area_name": area["name"],
            "focus_source": (
                "user_selected" if validated.get("focus_area_id") else "journal_cue"
            ),
            "title": editable["title"],
            "outcome": editable["outcome"],
            "motivation": editable["motivation"],
            "planned_sessions": sessions,
            "session_minutes": session,
            "planned_minutes": planned_minutes,
            "available_minutes": editable["available_minutes"],
            "confidence": editable["confidence"],
            "success_criteria": build_success_criteria(sessions, session),
            "assumptions": assumptions,
            "journal": {
                "characters": journal["characters"],
                "focus_confidence": journal["focus_confidence"],
                "focus_scores": journal["focus_scores"],
                "barriers": journal["barriers"],
                "signal_count": len(journal["signals"]),
                "note": journal["note"],
            },
            "checkins": [],
        }
        self.store.save(goal)
        return self.goal_detail(goal_id)

    def list_goals(self, limit: int = 100, now: datetime | None = None) -> list[dict]:
        result = []
        for goal in self.store.list_goals(limit=limit):
            summary = summarise(goal, now)
            result.append(
                {
                    "goal_id": goal["goal_id"],
                    "title": goal["title"],
                    "focus_area_id": goal["focus_area_id"],
                    "focus_area_name": goal["focus_area_name"],
                    "week_start": goal["week_start"],
                    "status": goal["status"],
                    "planned_sessions": goal["planned_sessions"],
                    "session_minutes": goal["session_minutes"],
                    "planned_minutes": goal["planned_minutes"],
                    "checkin_count": summary["checkin_count"],
                    "sessions_logged": summary["sessions_logged"],
                    "minutes_logged": summary["minutes_logged"],
                    "completion_percent": summary["completion_percent"],
                    "trend": summary["trend"],
                    "created_at": goal["created_at"],
                    "updated_at": goal["updated_at"],
                }
            )
        return result

    def get_goal(self, goal_id: str) -> dict:
        return self.store.load(goal_id)

    def goal_detail(self, goal_id: str, now: datetime | None = None) -> dict:
        goal = self.store.load(goal_id)
        return self._detail_for_goal(goal, now)

    def preview(
        self,
        goal_payload: dict,
        *,
        checkin: dict | None = None,
        complete: bool = False,
        now: datetime | None = None,
    ) -> dict:
        """Stateless summary used by the browser's local goal store.

        The Vercel function filesystem is ephemeral, so the browser keeps the
        confirmed goal locally and asks the service to recompute derivations.
        """
        goal = self._validate_client_goal(goal_payload)
        current = now or utc_now()
        if checkin is not None:
            goal = self._prepare_checkin(goal, checkin, current)
        if complete:
            goal = self._apply_complete(goal, current)
        return self._detail_for_goal(goal, current)

    def add_checkin(self, goal_id: str, payload: dict, now: datetime | None = None) -> dict:
        goal = self.store.load(goal_id)
        current = now or utc_now()
        goal = self._prepare_checkin(goal, payload, current)
        self.store.save(goal)
        return self._detail_for_goal(goal, current)

    def complete(self, goal_id: str, now: datetime | None = None) -> dict:
        goal = self.store.load(goal_id)
        current = now or utc_now()
        goal = self._apply_complete(goal, current)
        self.store.save(goal)
        return self._detail_for_goal(goal, current)

    def summary(self, goal_id: str, now: datetime | None = None) -> dict:
        goal = self.store.load(goal_id)
        summary = summarise(goal, now)
        return {
            "goal_id": goal_id,
            "summary": summary,
            "next_action": next_action(goal, summary, self.catalogue),
        }

    def _detail_for_goal(self, goal: dict, now: datetime | None = None) -> dict:
        summary = summarise(goal, now)
        action = next_action(goal, summary, self.catalogue)
        prompts = self.prompt_bank.select(
            focus_area_id=goal["focus_area_id"],
            barrier_ids=[item["id"] for item in goal["journal"].get("barriers", [])],
            confidence=goal["confidence"],
            phases=["checkin", "reflect"],
            limit=self.config["planning"]["max_prompts"],
        )
        return {
            "goal": goal,
            "summary": summary,
            "next_action": action,
            "prompts": prompts,
        }

    def _prepare_checkin(self, goal: dict, payload: dict, current: datetime) -> dict:
        if len(goal.get("checkins", [])) >= self.config["input"]["max_checkins"]:
            raise ValidationError("This goal has reached its check-in limit.", field="checkins")
        session_date = parse_date(
            payload.get("session_date", current.date().isoformat()),
            field="session_date",
        )
        week_start = date.fromisoformat(goal["week_start"])
        if session_date < week_start:
            raise ValidationError(
                "The check-in date is before the goal week starts.", field="session_date"
            )
        if session_date > current.date():
            raise ValidationError(
                "A check-in cannot be dated in the future.", field="session_date"
            )
        minutes = _bounded_int(payload.get("minutes"), "minutes", 1, 600)
        sessions = _bounded_int(payload.get("sessions", 1), "sessions", 1, 5)
        confidence = _bounded_int(
            payload.get("confidence_after"), "confidence_after", 1, 5
        )
        completed = payload.get("completed", True)
        if not isinstance(completed, bool):
            raise ValidationError("completed must be true or false.", field="completed")
        note = payload.get("note", "")
        if not isinstance(note, str):
            raise ValidationError("Note must be a string.", field="note")
        note = note.strip()
        if len(note) > self.config["input"]["max_note_characters"]:
            raise ValidationError(
                f"Keep the note under {self.config['input']['max_note_characters']} characters.",
                field="note",
            )
        goal = copy.deepcopy(goal)
        goal["checkins"].append(
            {
                "checkin_id": f"CHK-{len(goal['checkins']) + 1:04d}",
                "session_date": session_date.isoformat(),
                "minutes": minutes,
                "sessions": sessions,
                "confidence_after": confidence,
                "completed": completed,
                "note": note,
                "created_at": utc_timestamp(current),
            }
        )
        goal["updated_at"] = utc_timestamp(current)
        return goal

    def _apply_complete(self, goal: dict, current: datetime) -> dict:
        goal = copy.deepcopy(goal)
        goal["status"] = "completed"
        goal["completed_at"] = utc_timestamp(current)
        goal["updated_at"] = utc_timestamp(current)
        return goal

    def _validate_client_goal(self, payload: object) -> dict:
        if not isinstance(payload, dict):
            raise ValidationError("Goal state must be an object.", field="goal")
        goal = copy.deepcopy(payload)
        if not isinstance(goal.get("goal_id"), str) or not GOAL_ID_RE.match(goal["goal_id"]):
            raise ValidationError("Goal ID is invalid.", field="goal_id")
        if goal.get("status") not in {"active", "completed"}:
            raise ValidationError("Goal status is invalid.", field="status")
        required = (
            "title",
            "outcome",
            "week_start",
            "focus_area_id",
            "planned_sessions",
            "session_minutes",
            "available_minutes",
            "confidence",
            "journal",
            "checkins",
            "success_criteria",
            "assumptions",
        )
        for key in required:
            if key not in goal:
                raise ValidationError(f"Goal state is missing {key}.", field="goal")
        if not isinstance(goal["title"], str) or not goal["title"].strip():
            raise ValidationError("Goal title is invalid.", field="title")
        if not isinstance(goal["outcome"], str) or not goal["outcome"].strip():
            raise ValidationError("Goal outcome is invalid.", field="outcome")
        try:
            date.fromisoformat(goal["week_start"])
        except (TypeError, ValueError):
            raise ValidationError("Goal week_start is invalid.", field="week_start") from None
        area = self.catalogue.area(goal["focus_area_id"])
        goal["focus_area_name"] = area["name"]
        planning = self.config["planning"]
        goal["planned_sessions"] = _bounded_int(
            goal["planned_sessions"], "planned_sessions", 1, planning["max_sessions"]
        )
        goal["session_minutes"] = _bounded_int(
            goal["session_minutes"],
            "session_minutes",
            planning["min_session_minutes"],
            planning["max_session_minutes"],
        )
        goal["available_minutes"] = _bounded_int(
            goal["available_minutes"],
            "available_minutes",
            planning["min_available_minutes"],
            planning["max_available_minutes"],
        )
        goal["confidence"] = _bounded_int(goal["confidence"], "confidence", 1, 5)
        goal["planned_minutes"] = goal["planned_sessions"] * goal["session_minutes"]
        if goal["planned_minutes"] > goal["available_minutes"]:
            raise ValidationError(
                "Goal workload exceeds the reported available minutes.",
                field="planned_sessions",
            )
        if not isinstance(goal["journal"], dict):
            raise ValidationError("Goal journal cues are invalid.", field="journal")
        barriers = goal["journal"].get("barriers", [])
        if not isinstance(barriers, list) or any(
            not isinstance(item, dict) or not isinstance(item.get("id"), str)
            for item in barriers
        ):
            raise ValidationError("Goal barriers are invalid.", field="journal")
        if not isinstance(goal["checkins"], list):
            raise ValidationError("Goal check-ins are invalid.", field="checkins")
        for item in goal["checkins"]:
            if not isinstance(item, dict):
                raise ValidationError("Goal check-in is invalid.", field="checkins")
            _bounded_int(item.get("minutes"), "checkin.minutes", 1, 600)
            _bounded_int(item.get("sessions"), "checkin.sessions", 1, 5)
            _bounded_int(
                item.get("confidence_after"), "checkin.confidence_after", 1, 5
            )
            parse_date(item.get("session_date"), field="checkin.session_date")
        if not isinstance(goal["success_criteria"], list):
            goal["success_criteria"] = []
        if not isinstance(goal["assumptions"], list):
            goal["assumptions"] = []
        return goal
    def prompt_library(self) -> list[dict]:
        return self.prompt_bank.library()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _public_sample(self, sample: dict) -> dict:
        return {
            "id": sample["id"],
            "title": sample["title"],
            "text": sample["text"],
            "available_minutes": sample["available_minutes"],
            "session_minutes": sample["session_minutes"],
            "confidence": sample["confidence"],
            "motivation": sample["motivation"],
        }


def _bounded_int(value: object, field: str, minimum: int, maximum: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError("Use a whole number.", field=field)
    if value < minimum or value > maximum:
        raise ValidationError(f"Use a value between {minimum} and {maximum}.", field=field)
    return value


def _load_samples(path: str | Path | None = None) -> list[dict]:
    file_path = Path(path) if path is not None else DEFAULT_SAMPLES_PATH
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8-sig"))
    except OSError:
        return []
    except json.JSONDecodeError:
        return []
    samples = raw.get("samples") if isinstance(raw, dict) else None
    if not isinstance(samples, list):
        return []
    clean = []
    for sample in samples:
        if not isinstance(sample, dict):
            continue
        if not all(
            isinstance(sample.get(key), required)
            for key, required in (
                ("id", str),
                ("title", str),
                ("text", str),
                ("available_minutes", int),
                ("session_minutes", int),
                ("confidence", int),
                ("motivation", str),
            )
        ):
            continue
        clean.append(sample)
    return clean


def build_service(
    *,
    store_root: str | Path | None = None,
    config_path: str | Path | None = None,
    focus_path: str | Path | None = None,
    prompts_path: str | Path | None = None,
    samples_path: str | Path | None = None,
) -> ReflectionService:
    config = load_config(config_path or PROJECT_ROOT / "config.json")
    goals_dir = (
        Path(store_root) / "goals"
        if store_root is not None
        else PROJECT_ROOT / config["storage"]["goals_dir"]
    )
    return ReflectionService(
        config,
        load_catalogue(focus_path),
        load_prompts(prompts_path),
        GoalStore(goals_dir),
        samples=_load_samples(samples_path),
    )
