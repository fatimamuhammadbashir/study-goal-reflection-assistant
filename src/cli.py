"""Command-line interface for Study Lantern."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import PROJECT_ROOT
from .errors import AppError
from .service import build_service
from .text import utc_now


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="app.py",
        description="Deterministic weekly study goal reflection assistant.",
    )
    parser.add_argument("--store", default=None, help="Runtime goal directory (default: var).")
    parser.add_argument("--config", default=None, help="Optional config path.")
    parser.add_argument("--focus", dest="focus_path", default=None, help="Optional focus catalogue path.")
    parser.add_argument("--prompts", dest="prompts_path", default=None, help="Optional prompt bank path.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("samples", help="List synthetic journal samples.")

    propose = sub.add_parser("propose", help="Propose a weekly goal from a journal entry.")
    _journal_args(propose)
    _planning_args(propose, include_plan=False)
    propose.add_argument("--title", default="", help="Optional proposed title.")
    propose.add_argument("--motivation", default="", help="Optional motivation/outcome context.")

    confirm = sub.add_parser("confirm", help="Confirm and save a weekly goal.")
    _journal_args(confirm)
    _planning_args(confirm, include_plan=True)
    confirm.add_argument("--title", default="", help="Override the proposed title.")
    confirm.add_argument("--outcome", default="", help="Required success outcome.")
    confirm.add_argument("--motivation", default="", help="Optional motivation.")
    confirm.add_argument("--focus-area", default=None, help="Override the journal focus area.")

    list_cmd = sub.add_parser("list", help="List saved goals.")
    list_cmd.add_argument("--limit", type=int, default=50)

    show = sub.add_parser("show", help="Show one goal with progress and prompts.")
    show.add_argument("goal_id")

    summary = sub.add_parser("summary", help="Show the progress summary and next action.")
    summary.add_argument("goal_id")

    checkin = sub.add_parser("checkin", help="Log a self-reported check-in.")
    checkin.add_argument("goal_id")
    checkin.add_argument("--minutes", type=int, required=True)
    checkin.add_argument("--sessions", type=int, default=1)
    checkin.add_argument("--confidence", type=int, required=True, dest="confidence_after")
    checkin.add_argument("--date", default=None, help="ISO session date (default: today).")
    checkin.add_argument("--note", default="")

    complete = sub.add_parser("complete", help="Mark a goal complete.")
    complete.add_argument("goal_id")

    sub.add_parser("prompts", help="Print the reviewed prompt bank.")

    serve = sub.add_parser("serve-ui", help="Serve the built React app and JSON API.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--static-dir", default=None)

    return parser


def _journal_args(parser: argparse.ArgumentParser) -> None:
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--journal", help="Path to a UTF-8 journal text file.")
    source.add_argument("--text", help="Journal text passed directly.")


def _planning_args(parser: argparse.ArgumentParser, *, include_plan: bool) -> None:
    parser.add_argument("--available-minutes", type=int, default=180)
    parser.add_argument("--session-minutes", type=int, default=25)
    parser.add_argument("--confidence", type=int, default=3, help="Self-reported 1-5.")
    parser.add_argument("--week-start", default=None, help="ISO week-start date.")
    if include_plan:
        parser.add_argument("--planned-sessions", type=int, default=None)


def _journal_text(args) -> str:
    if args.text is not None:
        return args.text
    path = Path(args.journal)
    try:
        return path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise AppError(f"Could not read journal file: {path.name}", details=str(exc)) from None


def _payload(args, text: str) -> dict:
    payload = {
        "journal_text": text,
        "available_minutes": args.available_minutes,
        "session_minutes": args.session_minutes,
        "confidence": args.confidence,
        "week_start": args.week_start or utc_now().date().isoformat(),
        "title": getattr(args, "title", ""),
        "motivation": getattr(args, "motivation", ""),
    }
    if getattr(args, "focus_area", None):
        payload["focus_area_id"] = args.focus_area
    return payload


def _print_json(payload: object) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        service = build_service(
            store_root=args.store,
            config_path=args.config,
            focus_path=args.focus_path,
            prompts_path=args.prompts_path,
        )
        if args.command == "samples":
            _print_json({"samples": service.list_samples()})
            return 0
        if args.command == "propose":
            _print_json(service.propose(_payload(args, _journal_text(args))))
            return 0
        if args.command == "confirm":
            text = _journal_text(args)
            proposal = service.propose(_payload(args, text))
            goal = proposal["goal"]
            payload = _payload(args, text)
            payload.update(
                {
                    "title": args.title or goal["title"],
                    "outcome": args.outcome or goal["outcome"],
                    "planned_sessions": args.planned_sessions
                    if args.planned_sessions is not None
                    else goal["planned_sessions"],
                    "focus_area_id": args.focus_area or goal["focus_area_id"],
                }
            )
            _print_json(service.confirm(payload))
            return 0
        if args.command == "list":
            _print_json({"goals": service.list_goals(limit=args.limit)})
            return 0
        if args.command == "show":
            _print_json(service.goal_detail(args.goal_id))
            return 0
        if args.command == "summary":
            _print_json(service.summary(args.goal_id))
            return 0
        if args.command == "checkin":
            payload = {
                "minutes": args.minutes,
                "sessions": args.sessions,
                "confidence_after": args.confidence_after,
                "note": args.note,
            }
            if args.date:
                payload["session_date"] = args.date
            _print_json(service.add_checkin(args.goal_id, payload))
            return 0
        if args.command == "complete":
            _print_json(service.complete(args.goal_id))
            return 0
        if args.command == "prompts":
            _print_json({"prompts": service.prompt_library()})
            return 0
        if args.command == "serve-ui":
            from .web_server import run_web_server

            return run_web_server(
                service,
                host=args.host,
                port=args.port,
                static_dir=args.static_dir,
            )
        parser.error(f"Unknown command: {args.command}")
        return 2
    except AppError as exc:
        _print_json(exc.to_dict())
        return 2
    except OSError as exc:
        _print_json(
            {
                "error": {
                    "type": "io_error",
                    "message": "A file operation failed.",
                    "details": str(exc),
                }
            }
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
