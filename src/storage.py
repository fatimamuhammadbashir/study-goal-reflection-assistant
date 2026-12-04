"""Safe per-goal JSON storage.

A goal file contains only the goal, its derived journal cues and its check-ins.
Raw journal text is deliberately discarded after proposal and confirmation.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from .errors import NotFoundError, StorageError

GOAL_ID_RE = re.compile(r"^GOAL-\d{8}-\d{6}-[A-F0-9]{6}$")
CHECKIN_ID_RE = re.compile(r"^CHK-\d{4,}$")


class GoalStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, goal: dict) -> Path:
        goal_id = goal.get("goal_id")
        if not isinstance(goal_id, str) or not GOAL_ID_RE.match(goal_id):
            raise StorageError("Goal ID is invalid.", field="goal_id")
        target = self.root / f"{goal_id}.json"
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.root,
                suffix=".tmp",
                delete=False,
            ) as handle:
                temp_path = Path(handle.name)
                json.dump(goal, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, target)
        except OSError as exc:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise StorageError("Could not save the goal.", details=str(exc)) from None
        return target

    def load(self, goal_id: str) -> dict:
        path = self._path(goal_id)
        if not path.is_file():
            raise NotFoundError(f"Goal not found: {goal_id}", field="goal_id")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise StorageError("Could not read the goal.", details=str(exc)) from None
        except json.JSONDecodeError as exc:
            raise StorageError(
                "A stored goal is not valid JSON.", details=str(exc)
            ) from None
        if not isinstance(raw, dict) or raw.get("goal_id") != goal_id:
            raise StorageError("Stored goal does not match its identifier.", field="goal_id")
        return raw

    def list_goals(self, limit: int = 100) -> list[dict]:
        if not 1 <= limit <= 500:
            raise StorageError("Limit must be between 1 and 500.", field="limit")
        goals: list[dict] = []
        for path in self.root.glob("*.json"):
            if not path.is_file():
                continue
            if not GOAL_ID_RE.match(path.stem):
                continue
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(raw, dict) and raw.get("goal_id") == path.stem:
                goals.append(raw)
        goals.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
        return goals[:limit]

    def count_goals(self) -> int:
        return sum(
            1
            for path in self.root.glob("*.json")
            if path.is_file() and GOAL_ID_RE.match(path.stem)
        )

    def count_checkins(self) -> int:
        return sum(
            len(goal.get("checkins", []))
            for goal in self.list_goals(limit=500)
            if isinstance(goal.get("checkins"), list)
        )

    def _path(self, goal_id: str) -> Path:
        if not isinstance(goal_id, str) or not GOAL_ID_RE.match(goal_id):
            raise NotFoundError("Goal not found.", field="goal_id")
        return self.root / f"{goal_id}.json"
