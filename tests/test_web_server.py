import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src.service import build_service
from src.web_server import create_web_server
from tests.helpers import JOURNAL, WEEK_START, NOW, clean_payload


def request(url: str, headers: dict | None = None, data: bytes | None = None):
    try:
        with urlopen(Request(url, headers=headers or {}, data=data), timeout=10) as response:
            return response.status, dict(response.headers), response.read()
    except HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def request_json(url: str, headers: dict | None = None, data: bytes | None = None):
    status, response_headers, body = request(url, headers=headers, data=data)
    return status, response_headers, json.loads(body.decode("utf-8"))


def post_json(url: str, payload: dict | str, headers: dict | None = None):
    body = payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload).encode("utf-8")
    merged = {"Content-Type": "application/json"}
    merged.update(headers or {})
    return request_json(url, headers=merged, data=body)


class WebServerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.store_root = root / "var"
        self.static_dir = root / "dist"
        self.static_dir.mkdir()
        (self.static_dir / "index.html").write_text(
            '<!doctype html><html><body><div id="root">Study Lantern</div></body></html>',
            encoding="utf-8",
        )
        (self.static_dir / "assets").mkdir()
        (self.static_dir / "assets" / "app.js").write_text(
            "console.log('study lantern')", encoding="utf-8"
        )
        self.service = build_service(store_root=self.store_root)
        self.server = create_web_server(
            self.service, host="127.0.0.1", port=0, static_dir=self.static_dir
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def get(self, path):
        return request_json(self.base + path)

    def propose(self, **overrides):
        status, _, payload = post_json(self.base + "/api/proposals", clean_payload(**overrides))
        self.assertEqual(status, 200, payload)
        return payload

    def confirm(self, proposal=None, **overrides):
        proposal = proposal or self.propose()
        draft = proposal["goal"]
        payload = {
            **clean_payload(**overrides),
            "title": draft["title"],
            "outcome": draft["outcome"],
            "planned_sessions": draft["planned_sessions"],
            "focus_area_id": draft["focus_area_id"],
        }
        status, _, result = post_json(self.base + "/api/goals", payload)
        self.assertEqual(status, 201, result)
        return result

    def test_health_and_meta(self):
        status, headers, payload = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["service"], "study-goal-reflection-assistant")
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
        status, _, meta = self.get("/api/meta")
        self.assertEqual(status, 200)
        self.assertEqual(meta["app"], "Study Lantern")
        self.assertFalse(meta["guardrails"]["ability_inference"])

    def test_samples_and_prompts_endpoints(self):
        status, _, samples = self.get("/api/samples")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(samples["count"], 3)
        status, _, prompts = self.get("/api/prompts")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(prompts["count"], 20)

    def test_proposal_returns_derived_journal_and_prompts(self):
        status, _, payload = post_json(self.base + "/api/proposals", clean_payload())
        self.assertEqual(status, 200)
        self.assertEqual(payload["goal"]["focus_area_id"], "retrieval_practice")
        self.assertTrue(payload["requires_confirmation"])
        self.assertTrue(payload["prompts"])
        self.assertNotIn("journal_text", payload)

    def test_confirm_creates_and_lists_goal(self):
        created = self.confirm()
        goal_id = created["goal"]["goal_id"]
        self.assertTrue(goal_id.startswith("GOAL-"))
        status, _, listing = self.get("/api/goals")
        self.assertEqual(status, 200)
        self.assertEqual(listing["count"], 1)
        status, _, detail = self.get(f"/api/goals/{goal_id}")
        self.assertEqual(status, 200)
        self.assertEqual(detail["goal"]["goal_id"], goal_id)
        self.assertEqual(detail["summary"]["trend"], "not_enough_data")

    def test_checkin_and_summary_endpoints(self):
        created = self.confirm()
        goal_id = created["goal"]["goal_id"]
        payload = {
            "session_date": "2026-12-01",
            "minutes": 25,
            "sessions": 1,
            "confidence_after": 3,
            "note": "A short session.",
        }
        status, _, updated = post_json(self.base + f"/api/goals/{goal_id}/checkins", payload)
        self.assertEqual(status, 201)
        self.assertEqual(updated["summary"]["checkin_count"], 1)
        status, _, summary = self.get(f"/api/goals/{goal_id}/summary")
        self.assertEqual(status, 200)
        self.assertEqual(summary["summary"]["sessions_logged"], 1)

    def test_compute_previews_a_local_checkin_without_storage(self):
        created = self.confirm()
        goal = created["goal"]
        payload = {
            "goal": goal,
            "checkin": {
                "session_date": "2026-12-01",
                "minutes": 25,
                "sessions": 1,
                "confidence_after": 3,
            },
        }
        status, _, updated = post_json(self.base + "/api/compute", payload)
        self.assertEqual(status, 200, updated)
        self.assertEqual(updated["summary"]["checkin_count"], 1)
        self.assertEqual(
            len(self.service.get_goal(goal["goal_id"])["checkins"]), 0
        )

    def test_compute_rejects_an_invalid_goal(self):
        status, _, payload = post_json(self.base + "/api/compute", {"goal": {"goal_id": "bad"}})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "validation_error")
    def test_complete_endpoint(self):
        created = self.confirm()
        goal_id = created["goal"]["goal_id"]
        status, _, completed = post_json(self.base + f"/api/goals/{goal_id}/complete", {})
        self.assertEqual(status, 200)
        self.assertEqual(completed["goal"]["status"], "completed")

    def test_unknown_goal_and_api_endpoint(self):
        status, _, payload = self.get("/api/goals/GOAL-20261204-180000-FFFFFF")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["type"], "not_found")
        status, _, payload = self.get("/api/nope")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["type"], "not_found")

    def test_validation_error_envelope(self):
        status, _, payload = post_json(self.base + "/api/proposals", {"journal_text": "Short."})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "validation_error")
        self.assertEqual(payload["error"]["field"], "journal_text")

    def test_json_content_type_is_required(self):
        status, _, payload = post_json(
            self.base + "/api/proposals",
            '{"journal_text": "hello"}',
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(status, 415)
        self.assertEqual(payload["error"]["type"], "unsupported_media_type")

    def test_invalid_json_is_rejected(self):
        status, _, payload = post_json(self.base + "/api/proposals", "{oops")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["type"], "invalid_request")

    def test_static_spa_fallback_and_assets(self):
        status, headers, body = request(self.base + "/goals/GOAL-20261204-180000-ABCDEF")
        self.assertEqual(status, 200)
        self.assertIn(b"Study Lantern", body)
        self.assertIn("Content-Security-Policy", headers)
        status, _, body = request(self.base + "/assets/app.js")
        self.assertEqual(status, 200)
        self.assertIn(b"study lantern", body)

    def test_cors_only_allows_configured_origins(self):
        status, headers, _ = request(
            self.base + "/api/health",
            headers={"Origin": "http://localhost:5179"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "http://localhost:5179")
        status, headers, _ = request(
            self.base + "/api/health",
            headers={"Origin": "https://evil.example"},
        )
        self.assertEqual(status, 200)
        self.assertIsNone(headers.get("Access-Control-Allow-Origin"))

    def test_goal_id_path_traversal_is_rejected(self):
        status, _, payload = self.get("/api/goals/../../etc/passwd")
        self.assertIn(status, {404})
        self.assertEqual(payload["error"]["type"], "not_found")


if __name__ == "__main__":
    unittest.main()
