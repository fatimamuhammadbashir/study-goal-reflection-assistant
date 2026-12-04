"""Short end-to-end demonstration for Study Lantern."""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from src.service import build_service

PROJECT_ROOT = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 4, 18, 0, tzinfo=timezone.utc)
WEEK_START = "2026-11-30"


def _line(value: str) -> str:
    return value.encode("ascii", "replace").decode("ascii")


def main() -> int:
    sample = json.loads(
        (PROJECT_ROOT / "data" / "sample_journals.json").read_text(encoding="utf-8")
    )["samples"][0]
    with tempfile.TemporaryDirectory() as temporary:
        service = build_service(store_root=temporary)
        payload = {
            "journal_text": sample["text"],
            "available_minutes": sample["available_minutes"],
            "session_minutes": sample["session_minutes"],
            "confidence": sample["confidence"],
            "week_start": WEEK_START,
            "motivation": sample["motivation"],
        }
        proposal = service.propose(payload, now=NOW)
        goal_draft = proposal["goal"]
        confirmed = service.confirm(
            {
                **payload,
                "title": goal_draft["title"],
                "outcome": goal_draft["outcome"],
                "planned_sessions": goal_draft["planned_sessions"],
                "focus_area_id": goal_draft["focus_area_id"],
            },
            now=NOW,
        )
        goal_id = confirmed["goal"]["goal_id"]

        first = service.add_checkin(
            goal_id,
            {
                "session_date": "2026-12-01",
                "minutes": sample["session_minutes"],
                "sessions": 1,
                "confidence_after": 2,
                "note": "Tested myself with five questions; two topics were still unclear.",
            },
            now=NOW,
        )
        second = service.add_checkin(
            goal_id,
            {
                "session_date": "2026-12-03",
                "minutes": sample["session_minutes"],
                "sessions": 1,
                "confidence_after": 3,
                "note": "The second set felt easier because the questions were narrower.",
            },
            now=NOW,
        )
        summary = service.summary(goal_id, now=NOW)
        prompts = second["prompts"]
        lines = [
            "# Study Lantern demo transcript",
            "",
            "A deterministic end-to-end run inside a temporary store.",
            "",
            "## 1. Journal cues",
            "",
            f"- Focus: {proposal['journal']['focus_area_name']} ({proposal['journal']['focus_confidence']})",
            f"- Barriers: {', '.join(item['name'] for item in proposal['journal']['barriers']) or 'none'}",
            f"- Selected cues: {len(proposal['journal']['signals'])}",
            "",
            "## 2. Proposed goal",
            "",
            f"- Title: {proposal['goal']['title']}",
            f"- Workload: {proposal['goal']['planned_sessions']} x {proposal['goal']['session_minutes']} minutes",
            f"- Available: {proposal['goal']['available_minutes']} minutes",
            f"- Self-reported confidence: {proposal['goal']['confidence']}/5",
        ]
        lines += [f"- Assumption: {item}" for item in proposal["planning"]["assumptions"]]
        lines += [
            "",
            "## 3. Reflective prompts",
            "",
        ]
        lines += [f"- [{item['phase']}] {item['text']} ({'; '.join(item['match_reasons'])})" for item in proposal["prompts"]]
        lines += [
            "",
            "## 4. Confirmed goal",
            "",
            f"- Goal ID: {goal_id}",
            f"- Status: {confirmed['goal']['status']}",
            f"- Success criteria: {' | '.join(confirmed['goal']['success_criteria'])}",
            "",
            "## 5. Sparse-data guardrail",
            "",
            f"- After one check-in, trend = {first['summary']['trend']}.",
            f"- Data status = {first['summary']['data_status']}.",
            f"- Confidence trend: {first['summary']['average_confidence'] or 'withheld'}.",
            "",
            "## 6. Two self-reported check-ins",
            "",
            f"- Check-ins: {summary['summary']['checkin_count']}",
            f"- Sessions: {summary['summary']['sessions_logged']} of {summary['summary']['planned_sessions']}",
            f"- Minutes: {summary['summary']['minutes_logged']} of {summary['summary']['planned_minutes']}",
            f"- Trend: {summary['summary']['trend']}",
            f"- Observations: {' '.join(summary['summary']['observations'])}",
            "",
            "## 7. Next action",
            "",
            f"- Rule: {summary['next_action']['rule_id']}",
            f"- Action: {summary['next_action']['action']}",
            f"- Rationale: {summary['next_action']['rationale']}",
            "",
            "## 8. Check-in prompts",
            "",
        ]
        lines += [f"- [{item['phase']}] {item['text']}" for item in prompts]
        lines += [
            "",
            "## Guardrail",
            "",
            "No raw journal text is stored. Progress is computed only from self-reported check-ins. "
            "One check-in never produces a trend claim.",
        ]
        transcript = _line("\n".join(lines)) + "\n"
        output = PROJECT_ROOT / "outputs" / "demo_transcript.md"
        output.parent.mkdir(exist_ok=True)
        output.write_text(transcript, encoding="utf-8")
        print(transcript)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
