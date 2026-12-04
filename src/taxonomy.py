"""Loading and validating the reviewed focus-area and barrier catalogue."""

from __future__ import annotations

import json
from pathlib import Path

from .errors import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FOCUS_PATH = PROJECT_ROOT / "data" / "focus_areas.json"


class FocusCatalogue:
    def __init__(self, areas: list[dict], barriers: list[dict]) -> None:
        self.areas = areas
        self.barriers = barriers
        self._areas_by_id = {area["id"]: area for area in areas}

    def area(self, area_id: str) -> dict:
        try:
            return self._areas_by_id[area_id]
        except KeyError:
            raise ValidationError("Choose a focus area from the catalogue.", field="focus_area_id") from None

    def area_ids(self) -> list[str]:
        return [area["id"] for area in self.areas]

    def public_areas(self) -> list[dict]:
        return [
            {
                "id": area["id"],
                "name": area["name"],
                "description": area["description"],
                "default_action": area["default_action"],
                "strategies": list(area["strategies"]),
            }
            for area in self.areas
        ]


def load_catalogue(path: str | Path | None = None) -> FocusCatalogue:
    file_path = Path(path) if path is not None else DEFAULT_FOCUS_PATH
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ValidationError(
            f"Could not read focus catalogue: {file_path.name}", details=str(exc)
        ) from None
    except json.JSONDecodeError as exc:
        raise ValidationError(
            f"Focus catalogue is not valid JSON: {file_path.name}",
            details=f"line {exc.lineno}, column {exc.colno}",
        ) from None
    if not isinstance(raw, dict):
        raise ValidationError("Focus catalogue must be an object.")
    areas = raw.get("areas")
    barriers = raw.get("barriers")
    if not isinstance(areas, list) or not areas:
        raise ValidationError("Focus catalogue must include a non-empty areas list.")
    if not isinstance(barriers, list):
        raise ValidationError("Focus catalogue must include a barriers list.")

    seen: set[str] = set()
    clean_areas: list[dict] = []
    for index, area in enumerate(areas):
        if not isinstance(area, dict):
            raise ValidationError(f"Focus area {index} must be an object.")
        for key in ("id", "name", "description", "default_action"):
            if not isinstance(area.get(key), str) or not area[key].strip():
                raise ValidationError(f"Focus area {index}.{key} must be a non-empty string.")
        if area["id"] in seen:
            raise ValidationError(f"Duplicate focus area id: {area['id']}")
        seen.add(area["id"])
        for key in ("strategies", "phrases", "keywords"):
            value = area.get(key)
            if not isinstance(value, list) or not value:
                raise ValidationError(f"Focus area {area['id']}.{key} must be a non-empty list.")
            if any(not isinstance(item, str) or not item.strip() for item in value):
                raise ValidationError(f"Focus area {area['id']}.{key} must contain strings.")
        clean_areas.append(area)

    clean_barriers: list[dict] = []
    barrier_ids: set[str] = set()
    for index, barrier in enumerate(barriers):
        if not isinstance(barrier, dict):
            raise ValidationError(f"Barrier {index} must be an object.")
        for key in ("id", "name"):
            if not isinstance(barrier.get(key), str) or not barrier[key].strip():
                raise ValidationError(f"Barrier {index}.{key} must be a non-empty string.")
        if barrier["id"] in barrier_ids:
            raise ValidationError(f"Duplicate barrier id: {barrier['id']}")
        barrier_ids.add(barrier["id"])
        for key in ("phrases", "keywords"):
            value = barrier.get(key)
            if not isinstance(value, list):
                raise ValidationError(f"Barrier {barrier['id']}.{key} must be a list.")
            if any(not isinstance(item, str) or not item.strip() for item in value):
                raise ValidationError(f"Barrier {barrier['id']}.{key} must contain strings.")
        clean_barriers.append(barrier)

    return FocusCatalogue(clean_areas, clean_barriers)
