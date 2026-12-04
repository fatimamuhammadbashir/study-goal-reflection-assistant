"""Configuration loading and validation."""

from __future__ import annotations

import json
from pathlib import Path

from .errors import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"


def load_config(path: str | Path | None = None) -> dict:
    config_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ValidationError(
            f"Could not read config file: {config_path.name}",
            details=str(exc),
        ) from None
    except json.JSONDecodeError as exc:
        raise ValidationError(
            f"Config is not valid JSON: {config_path.name}",
            details=f"line {exc.lineno}, column {exc.colno}",
        ) from None
    return validate_config(raw)


def _positive_int(mapping: dict, key: str, prefix: str, minimum: int = 1) -> int:
    value = mapping.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValidationError(
            f"Config {prefix}.{key} must be a whole number of at least {minimum}."
        )
    return value


def validate_config(raw: object) -> dict:
    if not isinstance(raw, dict):
        raise ValidationError("Config must be a JSON object.")
    for key in ("version", "input", "planning", "storage"):
        if key not in raw:
            raise ValidationError(f"Config is missing required key: {key}")

    data = raw["input"]
    if not isinstance(data, dict):
        raise ValidationError("Config input must be an object.")
    _positive_int(data, "min_journal_characters", "input", 20)
    _positive_int(data, "max_journal_characters", "input", 20)
    _positive_int(data, "max_title_characters", "input", 10)
    _positive_int(data, "max_outcome_characters", "input", 20)
    _positive_int(data, "max_note_characters", "input", 20)
    _positive_int(data, "max_checkins", "input", 1)
    if data["min_journal_characters"] >= data["max_journal_characters"]:
        raise ValidationError(
            "Config input.min_journal_characters must be less than the maximum."
        )

    planning = raw["planning"]
    if not isinstance(planning, dict):
        raise ValidationError("Config planning must be an object.")
    _positive_int(planning, "min_available_minutes", "planning", 15)
    _positive_int(planning, "max_available_minutes", "planning", 15)
    _positive_int(planning, "default_available_minutes", "planning", 15)
    _positive_int(planning, "min_session_minutes", "planning", 5)
    _positive_int(planning, "max_session_minutes", "planning", 5)
    _positive_int(planning, "max_sessions", "planning", 1)
    _positive_int(planning, "max_prompts", "planning", 1)
    if planning["min_available_minutes"] > planning["max_available_minutes"]:
        raise ValidationError("Config available-minute minimum exceeds the maximum.")
    if not (
        planning["min_available_minutes"]
        <= planning["default_available_minutes"]
        <= planning["max_available_minutes"]
    ):
        raise ValidationError(
            "Config default_available_minutes must be inside the available range."
        )
    if planning["min_session_minutes"] > planning["max_session_minutes"]:
        raise ValidationError("Config session-minute minimum exceeds the maximum.")
    if planning["max_session_minutes"] > planning["max_available_minutes"]:
        raise ValidationError(
            "Config max_session_minutes cannot exceed max_available_minutes."
        )
    options = planning.get("session_minute_options")
    if not isinstance(options, list) or not options:
        raise ValidationError(
            "Config planning.session_minute_options must be a non-empty list."
        )
    if any(
        not isinstance(item, int)
        or isinstance(item, bool)
        or item < planning["min_session_minutes"]
        or item > planning["max_session_minutes"]
        for item in options
    ):
        raise ValidationError(
            "Config session-minute options must be whole numbers inside the session range."
        )
    buffer_ratio = planning.get("buffer_ratio")
    if (
        not isinstance(buffer_ratio, (int, float))
        or isinstance(buffer_ratio, bool)
        or not 0.1 <= float(buffer_ratio) <= 1.0
    ):
        raise ValidationError("Config planning.buffer_ratio must be between 0.1 and 1.0.")
    caps = planning.get("confidence_caps")
    if not isinstance(caps, dict):
        raise ValidationError("Config planning.confidence_caps must be an object.")
    for score in range(1, 6):
        value = caps.get(str(score))
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValidationError(
                f"Config planning.confidence_caps.{score} must be a positive whole number."
            )
        if value > planning["max_sessions"]:
            raise ValidationError(
                f"Config planning.confidence_caps.{score} cannot exceed max_sessions."
            )

    storage = raw["storage"]
    if not isinstance(storage, dict) or not isinstance(storage.get("goals_dir"), str):
        raise ValidationError("Config storage.goals_dir must be a string.")
    if not storage["goals_dir"].strip():
        raise ValidationError("Config storage.goals_dir must not be blank.")

    return raw
