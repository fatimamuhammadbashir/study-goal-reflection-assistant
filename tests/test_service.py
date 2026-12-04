import json
import tempfile
import unittest

from src.errors import NotFoundError, ValidationError
from src.service import build_service
from tests.helpers import NOW, clean_payload, confirm_goal, make_service


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.service = make_service(self.temporary.name)

    def test_health_and_meta_include_guardrails(self):
        health = self.service.health()
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["goal_count"], 0)
        meta = self.service.meta()
        self.assertEqual(meta["app"], "Study Lantern")
        self.assertFalse(meta["guardrails"]["ability_inference"])
        self.assertTrue(meta["guardrails"]["raw_journal_stored"] is False)
        self.assertGreaterEqual(len(meta["focus_areas"]), 6)
        self.assertGreaterEqual(len(meta["samples"]), 3)

    def test_list_samples_returns_synthetic_journals(self):
        samples = self.service.list_samples()
        self.assertGreaterEqual(len(samples), 3)
        self.assertIn("biology", samples[0]["text"].lower())

    def test_propose_returns_goal_and_prompts_without_raw_text(self):
        proposal = self.service.propose(clean_payload(), now=NOW)
        self.assertTrue(proposal["requires_confirmation"])
        self.assertEqual(proposal["goal"]["focus_area_id"], "retrieval_practice")
        self.assertEqual(proposal["goal"]["planned_sessions"], 2)
        self.assertTrue(proposal["prompts"])
        self.assertNotIn("journal_text", proposal)
        self.assertNotIn(clean_payload()["journal_text"], json.dumps(proposal))

    def test_confirm_saves_goal_and_does_not_store_raw_journal(self):
        detail, proposal = confirm_goal(self.service)
        goal = detail["goal"]
        self.assertEqual(goal["status"], "active")
        self.assertEqual(goal["focus_area_id"], "retrieval_practice")
        self.assertEqual(goal["planned_sessions"], proposal["goal"]["planned_sessions"])
        self.assertNotIn("journal_text", goal)
        self.assertNotIn(clean_payload()["journal_text"], json.dumps(goal))
        self.assertNotIn("signals", goal["journal"])
        self.assertIn("signal_count", goal["journal"])
        self.assertTrue(goal["success_criteria"])

    def test_goal_can_be_listed_and_loaded(self):
        detail, _ = confirm_goal(self.service)
        goal_id = detail["goal"]["goal_id"]
        goals = self.service.list_goals(now=NOW)
        self.assertEqual(len(goals), 1)
        self.assertEqual(goals[0]["goal_id"], goal_id)
        loaded = self.service.get_goal(goal_id)
        self.assertEqual(loaded["goal_id"], goal_id)

    def test_goal_detail_has_summary_and_prompts(self):
        detail, _ = confirm_goal(self.service)
        goal_id = detail["goal"]["goal_id"]
        refreshed = self.service.goal_detail(goal_id, now=NOW)
        self.assertEqual(refreshed["summary"]["checkin_count"], 0)
        self.assertEqual(refreshed["summary"]["trend"], "not_enough_data")
        self.assertIn(refreshed["next_action"]["rule_id"], {"start_with_one_checkin"})
        self.assertTrue(refreshed["prompts"])

    def test_checkin_updates_progress_and_returns_new_summary(self):
        detail, _ = confirm_goal(self.service)
        goal_id = detail["goal"]["goal_id"]
        updated = self.service.add_checkin(
            goal_id,
            {
                "session_date": "2026-12-01",
                "minutes": 25,
                "sessions": 1,
                "confidence_after": 3,
                "note": "One focused session.",
            },
            now=NOW,
        )
        self.assertEqual(updated["summary"]["checkin_count"], 1)
        self.assertEqual(updated["summary"]["sessions_logged"], 1)
        self.assertEqual(updated["summary"]["trend"], "single_checkin")
        self.assertEqual(len(updated["goal"]["checkins"]), 1)
        self.assertEqual(updated["goal"]["checkins"][0]["checkin_id"], "CHK-0001")

    def test_checkin_before_week_start_is_rejected(self):
        detail, _ = confirm_goal(self.service)
        with self.assertRaisesRegex(ValidationError, "before the goal week"):
            self.service.add_checkin(
                detail["goal"]["goal_id"],
                {
                    "session_date": "2026-11-01",
                    "minutes": 25,
                    "confidence_after": 3,
                },
                now=NOW,
            )

    def test_future_checkin_is_rejected(self):
        detail, _ = confirm_goal(self.service)
        with self.assertRaisesRegex(ValidationError, "future"):
            self.service.add_checkin(
                detail["goal"]["goal_id"],
                {
                    "session_date": "2026-12-10",
                    "minutes": 25,
                    "confidence_after": 3,
                },
                now=NOW,
            )

    def test_checkin_rejects_long_note(self):
        detail, _ = confirm_goal(self.service)
        with self.assertRaisesRegex(ValidationError, "note"):
            self.service.add_checkin(
                detail["goal"]["goal_id"],
                {
                    "session_date": "2026-12-01",
                    "minutes": 25,
                    "confidence_after": 3,
                    "note": "x" * 501,
                },
                now=NOW,
            )

    def test_complete_sets_status_and_is_idempotent(self):
        detail, _ = confirm_goal(self.service)
        goal_id = detail["goal"]["goal_id"]
        completed = self.service.complete(goal_id, now=NOW)
        self.assertEqual(completed["goal"]["status"], "completed")
        self.assertIn("completed_at", completed["goal"])
        again = self.service.complete(goal_id, now=NOW)
        self.assertEqual(again["goal"]["status"], "completed")

    def test_confirmation_requires_a_focus_when_journal_is_neutral(self):
        with self.assertRaisesRegex(ValidationError, "focus area"):
            self.service.confirm(
                {
                    **clean_payload(
                        journal_text="The weather was quiet and I walked to the library before lunch."
                    ),
                    "title": "A neutral goal",
                    "outcome": "Do one session",
                    "planned_sessions": 1,
                },
                now=NOW,
            )

    def test_missing_goal_is_not_found(self):
        with self.assertRaises(NotFoundError):
            self.service.goal_detail("GOAL-20261204-180000-FFFFFF")

    def test_two_checkins_allow_a_progress_pattern(self):
        detail, _ = confirm_goal(self.service)
        goal_id = detail["goal"]["goal_id"]
        self.service.add_checkin(
            goal_id,
            {"session_date": "2026-12-01", "minutes": 25, "sessions": 1, "confidence_after": 2},
            now=NOW,
        )
        updated = self.service.add_checkin(
            goal_id,
            {"session_date": "2026-12-03", "minutes": 25, "sessions": 1, "confidence_after": 3},
            now=NOW,
        )
        self.assertEqual(updated["summary"]["checkin_count"], 2)
        self.assertEqual(updated["summary"]["average_confidence"], 2.5)
        self.assertEqual(updated["summary"]["data_status"], "enough_for_pattern")

    def test_preview_applies_checkin_without_writing(self):
        detail, _ = confirm_goal(self.service)
        goal = detail["goal"]
        preview = self.service.preview(
            goal,
            checkin={
                "session_date": "2026-12-01",
                "minutes": 25,
                "sessions": 1,
                "confidence_after": 3,
                "note": "Local-only preview.",
            },
            now=NOW,
        )
        self.assertEqual(preview["summary"]["checkin_count"], 1)
        self.assertEqual(preview["summary"]["trend"], "single_checkin")
        self.assertEqual(len(self.service.get_goal(goal["goal_id"])["checkins"]), 0)

    def test_preview_can_close_a_goal_without_writing(self):
        detail, _ = confirm_goal(self.service)
        goal = detail["goal"]
        preview = self.service.preview(goal, complete=True, now=NOW)
        self.assertEqual(preview["goal"]["status"], "completed")
        self.assertEqual(self.service.get_goal(goal["goal_id"])["status"], "active")

    def test_preview_rejects_an_invalid_local_goal(self):
        with self.assertRaisesRegex(ValidationError, "Goal ID"):
            self.service.preview({"goal_id": "not-a-goal"}, now=NOW)
    def test_prompt_library_is_public_and_reviewed(self):
        prompts = self.service.prompt_library()
        self.assertGreaterEqual(len(prompts), 20)
        self.assertTrue(all("match_reasons" in item for item in prompts))


if __name__ == "__main__":
    unittest.main()
