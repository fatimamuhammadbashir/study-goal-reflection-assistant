"""Reviewed reflective-prompt bank and deterministic retrieval."""

from __future__ import annotations

import json
from pathlib import Path

from .errors import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROMPTS_PATH = PROJECT_ROOT / "data" / "prompts.json"
PHASES = ("plan", "checkin", "reflect")
PHASE_ORDER = {phase: index for index, phase in enumerate(PHASES)}


class PromptBank:
    def __init__(self, prompts: list[dict]) -> None:
        self.prompts = prompts

    def select(
        self,
        *,
        focus_area_id: str | None,
        barrier_ids: list[str] | set[str],
        confidence: int,
        phases: list[str],
        limit: int,
    ) -> list[dict]:
        barriers = set(barrier_ids)
        scored: list[tuple[int, dict, list[str]]] = []
        for prompt in self.prompts:
            if prompt["phase"] not in phases:
                continue
            score = 1
            reasons: list[str] = ["general reflection prompt"]
            if prompt["focus_area_id"] == focus_area_id:
                score += 3
                reasons = [f"matches the {focus_area_id.replace('_', ' ')} focus"]
            elif prompt["focus_area_id"] is None:
                score += 1
            else:
                continue
            tags = set(prompt["tags"])
            matched_barriers = sorted(tags & barriers)
            if matched_barriers:
                score += 2 * len(matched_barriers)
                reasons.append(
                    "matches reported barrier: " + ", ".join(matched_barriers)
                )
            if confidence <= 2 and "low_confidence" in tags:
                score += 2
                reasons.append("suits the self-reported low-confidence band")
            scored.append((score, prompt, reasons))

        scored.sort(
            key=lambda item: (
                -item[0],
                PHASE_ORDER[item[1]["phase"]],
                item[1]["id"],
            )
        )

        selected: list[dict] = []
        used: set[str] = set()
        for phase in phases:
            for _, prompt, reasons in scored:
                if prompt["phase"] != phase or prompt["id"] in used:
                    continue
                selected.append(_public_prompt(prompt, reasons))
                used.add(prompt["id"])
                break
        for _, prompt, reasons in scored:
            if len(selected) >= limit:
                break
            if prompt["id"] in used:
                continue
            selected.append(_public_prompt(prompt, reasons))
            used.add(prompt["id"])
        return selected[:limit]

    def library(self) -> list[dict]:
        return [_public_prompt(prompt, ["reviewed prompt bank"]) for prompt in self.prompts]


def _public_prompt(prompt: dict, reasons: list[str]) -> dict:
    return {
        "prompt_id": prompt["id"],
        "phase": prompt["phase"],
        "focus_area_id": prompt["focus_area_id"],
        "text": prompt["text"],
        "rationale": prompt["rationale"],
        "match_reasons": list(dict.fromkeys(reasons)),
    }


def load_prompts(path: str | Path | None = None) -> PromptBank:
    file_path = Path(path) if path is not None else DEFAULT_PROMPTS_PATH
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ValidationError(
            f"Could not read prompt bank: {file_path.name}", details=str(exc)
        ) from None
    except json.JSONDecodeError as exc:
        raise ValidationError(
            f"Prompt bank is not valid JSON: {file_path.name}",
            details=f"line {exc.lineno}, column {exc.colno}",
        ) from None
    if not isinstance(raw, dict) or not isinstance(raw.get("prompts"), list):
        raise ValidationError("Prompt bank must include a prompts list.")
    prompts: list[dict] = []
    seen: set[str] = set()
    for index, item in enumerate(raw["prompts"]):
        if not isinstance(item, dict):
            raise ValidationError(f"Prompt {index} must be an object.")
        for key in ("id", "phase", "text", "rationale"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValidationError(f"Prompt {index}.{key} must be a non-empty string.")
        if item["id"] in seen:
            raise ValidationError(f"Duplicate prompt id: {item['id']}")
        seen.add(item["id"])
        if item["phase"] not in PHASES:
            raise ValidationError(f"Prompt {item['id']} has an invalid phase.")
        focus = item.get("focus_area_id")
        if focus is not None and (not isinstance(focus, str) or not focus.strip()):
            raise ValidationError(
                f"Prompt {item['id']}.focus_area_id must be null or a string."
            )
        tags = item.get("tags")
        if not isinstance(tags, list) or any(
            not isinstance(tag, str) or not tag.strip() for tag in tags
        ):
            raise ValidationError(f"Prompt {item['id']}.tags must be a list of strings.")
        prompts.append(item)
    if not prompts:
        raise ValidationError("Prompt bank must not be empty.")
    return PromptBank(prompts)
