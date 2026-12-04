"""Local JSON API and static host for the Study Lantern browser app."""

from __future__ import annotations

import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import APP_NAME, SERVICE_NAME, __version__
from .errors import AppError, NotFoundError
from .service import ReflectionService
from .storage import GOAL_ID_RE

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATIC_DIR = PROJECT_ROOT / "frontend" / "dist"
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5179",
    "http://127.0.0.1:5179",
)
MAX_BODY_BYTES = 64 * 1024
MAX_DRAIN_BYTES = 1024 * 1024

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

STATIC_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "base-uri 'none'; "
    "form-action 'none'; "
    "frame-ancestors 'none'"
)


class HttpError(Exception):
    def __init__(self, status: int, error_type: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.error_type = error_type
        self.message = message


def _as_int(value: str, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a whole number.") from None


def _limit(params: dict, default: int, maximum: int) -> int:
    if "limit" not in params:
        return default
    value = _as_int(params["limit"][0], "limit")
    if value < 1 or value > maximum:
        raise ValueError(f"limit must be between 1 and {maximum}.")
    return value


class StudyLanternHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        address,
        service: ReflectionService,
        *,
        static_dir: str | Path | None = None,
        cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS,
    ) -> None:
        super().__init__(address, WebHandler)
        self.service = service
        self.static_dir = Path(static_dir) if static_dir else DEFAULT_STATIC_DIR
        self.cors_origins = set(cors_origins)


class WebHandler(BaseHTTPRequestHandler):
    server_version = f"StudyLantern/{__version__}"

    @property
    def app_server(self) -> StudyLanternHTTPServer:
        return self.server  # type: ignore[return-value]

    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        return

    def do_OPTIONS(self) -> None:  # noqa: N802 - stdlib naming
        self.send_response(204)
        self._cors_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        params = parse_qs(parsed.query, keep_blank_values=True)
        try:
            if path == "/api" or path.startswith("/api/"):
                api_path = path[4:].rstrip("/") or "/"
                self._handle_api_get(api_path, params)
                return
            self._serve_static(path)
        except HttpError as exc:
            self._error(exc.status, exc.error_type, exc.message)
        except NotFoundError as exc:
            self._app_error(404, exc)
        except AppError as exc:
            self._app_error(400, exc)
        except ValueError as exc:
            self._error(400, "invalid_request", str(exc))
        except Exception as exc:  # pragma: no cover - defensive boundary
            print(f"Unexpected server error: {exc}", file=sys.stderr)
            self._error(500, "internal_error", "Unexpected server error.")

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if not (path == "/api" or path.startswith("/api/")):
                self._error(404, "not_found", "Unknown API endpoint.")
                return
            api_path = path[4:].rstrip("/") or "/"
            self._handle_api_post(api_path)
        except HttpError as exc:
            self._error(exc.status, exc.error_type, exc.message)
        except NotFoundError as exc:
            self._app_error(404, exc)
        except AppError as exc:
            self._app_error(400, exc)
        except ValueError as exc:
            self._error(400, "invalid_request", str(exc))
        except Exception as exc:  # pragma: no cover - defensive boundary
            print(f"Unexpected server error: {exc}", file=sys.stderr)
            self._error(500, "internal_error", "Unexpected server error.")

    # ------------------------------------------------------------------
    # GET routes
    # ------------------------------------------------------------------

    def _handle_api_get(self, path: str, params: dict) -> None:
        service = self.app_server.service
        if path == "/health":
            self._send_json(200, service.health())
            return
        if path == "/meta":
            self._send_json(200, service.meta())
            return
        if path == "/samples":
            samples = service.list_samples()
            self._send_json(200, {"count": len(samples), "samples": samples})
            return
        if path == "/prompts":
            prompts = service.prompt_library()
            self._send_json(200, {"count": len(prompts), "prompts": prompts})
            return
        if path == "/goals":
            limit = _limit(params, 100, 200)
            goals = service.list_goals(limit=limit)
            self._send_json(
                200,
                {
                    "count": len(goals),
                    "total": service.health()["goal_count"],
                    "limit": limit,
                    "goals": goals,
                },
            )
            return
        if path.startswith("/goals/"):
            rest = path[len("/goals/") :]
            parts = [part for part in rest.split("/") if part]
            if not parts or not GOAL_ID_RE.match(parts[0]):
                self._error(404, "not_found", "Goal not found.")
                return
            goal_id = parts[0]
            if len(parts) == 1:
                self._send_json(200, service.goal_detail(goal_id))
                return
            if len(parts) == 2 and parts[1] == "summary":
                self._send_json(200, service.summary(goal_id))
                return
        self._error(404, "not_found", "Unknown API endpoint.")

    # ------------------------------------------------------------------
    # POST routes
    # ------------------------------------------------------------------

    def _handle_api_post(self, path: str) -> None:
        service = self.app_server.service
        if path == "/proposals":
            payload = self._read_json()
            self._send_json(200, service.propose(payload))
            return
        if path == "/compute":
            payload = self._read_json()
            goal = payload.get("goal")
            checkin = payload.get("checkin")
            complete = payload.get("complete", False)
            if checkin is not None and not isinstance(checkin, dict):
                raise HttpError(
                    400, "invalid_request", "checkin must be an object when provided."
                )
            if not isinstance(complete, bool):
                raise HttpError(400, "invalid_request", "complete must be true or false.")
            self._send_json(
                200,
                service.preview(goal, checkin=checkin, complete=complete),
            )
            return
        if path == "/goals":
            payload = self._read_json()
            self._send_json(201, service.confirm(payload))
            return
        if path.startswith("/goals/"):
            rest = path[len("/goals/") :]
            parts = [part for part in rest.split("/") if part]
            if len(parts) == 2 and GOAL_ID_RE.match(parts[0]):
                goal_id = parts[0]
                if parts[1] == "checkins":
                    payload = self._read_json()
                    self._send_json(201, service.add_checkin(goal_id, payload))
                    return
                if parts[1] == "complete":
                    self._read_json(optional=True)
                    self._send_json(200, service.complete(goal_id))
                    return
        self._error(404, "not_found", "Unknown API endpoint.")

    def _read_json(self, *, optional: bool = False) -> dict:
        content_type = self.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if content_type != "application/json":
            if optional and content_type == "":
                return {}
            raise HttpError(
                415,
                "unsupported_media_type",
                "Content-Type must be application/json.",
            )
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            if optional:
                return {}
            raise HttpError(411, "length_required", "Content-Length is required.")
        try:
            length = int(raw_length)
        except ValueError:
            raise HttpError(400, "invalid_request", "Invalid Content-Length.") from None
        if length < 0:
            raise HttpError(400, "invalid_request", "Invalid Content-Length.")
        if length == 0:
            if optional:
                return {}
            raise HttpError(400, "invalid_request", "Request body must not be empty.")
        if length > MAX_BODY_BYTES:
            if length <= MAX_DRAIN_BYTES:
                try:
                    self.rfile.read(length)
                except OSError:
                    pass
            raise HttpError(413, "payload_too_large", "Request body is too large.")
        body = self.rfile.read(length)
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            raise HttpError(400, "invalid_request", "Request body must be UTF-8.") from None
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            raise HttpError(400, "invalid_request", "Request body is not valid JSON.") from None
        if not isinstance(payload, dict):
            raise HttpError(400, "invalid_request", "Request body must be a JSON object.")
        return payload

    # ------------------------------------------------------------------
    # Responses and static files
    # ------------------------------------------------------------------

    def _app_error(self, status: int, exc: AppError) -> None:
        payload = exc.to_dict()
        error = payload.get("error", {})
        if isinstance(error, dict):
            self._send_json(status, payload)
            return
        self._error(status, "application_error", str(exc))

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, error_type: str, message: str) -> None:
        self._send_json(status, {"error": {"type": error_type, "message": message}})

    def _cors_headers(self) -> None:
        origin = self.headers.get("Origin")
        if origin and origin in self.app_server.cors_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _serve_static(self, path: str) -> None:
        static_dir = self.app_server.static_dir
        index = static_dir / "index.html"
        if not index.exists():
            self._error(
                404,
                "frontend_not_built",
                (
                    "Frontend build not found. Run 'npm install' and 'npm run build' "
                    "inside frontend/, or use 'npm run dev'."
                ),
            )
            return
        relative = path.lstrip("/")
        candidate = (static_dir / relative).resolve() if relative else index.resolve()
        try:
            candidate.relative_to(static_dir.resolve())
        except ValueError:
            candidate = index.resolve()
        if candidate.is_file():
            self._send_file(candidate)
            return
        if Path(relative).suffix:
            self._error(404, "not_found", "Static file not found.")
            return
        self._send_file(index.resolve())

    def _send_file(self, path: Path) -> None:
        try:
            body = path.read_bytes()
        except OSError as exc:
            self._error(500, "static_error", str(exc))
            return
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in {
            "application/javascript",
            "application/json",
            "image/svg+xml",
        }:
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        if content_type.startswith("text/html"):
            self.send_header("Content-Security-Policy", STATIC_CSP)
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)


def create_web_server(
    service: ReflectionService,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
    static_dir: str | Path | None = None,
    cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS,
) -> StudyLanternHTTPServer:
    return StudyLanternHTTPServer(
        (host, port),
        service,
        static_dir=static_dir,
        cors_origins=cors_origins,
    )


def run_web_server(
    service: ReflectionService,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
    static_dir: str | Path | None = None,
) -> int:
    server = create_web_server(
        service,
        host=host,
        port=port,
        static_dir=static_dir,
    )
    actual_host, actual_port = server.server_address[:2]
    print(f"Study Lantern: http://{actual_host}:{actual_port}")
    print(f"Frontend build: {server.static_dir}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()
    return 0
