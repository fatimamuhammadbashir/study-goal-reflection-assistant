import unittest
from datetime import datetime, timezone

from src.progress import next_action, summarise
from src.taxonomy import load_catalogue

NOW = datetime(2026, 12, 4, 18, 0, tzinfo=timezone.utc)


def goal_fixture(**overrides):
    goal = {
        "goal_id": "GOAL-20261204-180000-ABCDEF",
        "status": "active",
        "week_start": "2026-11-30",
        "focus_area_id": "retrieval_practice",
        "planned_sessions": 4,
        "session_minutes": 25,
        "planned_minutes": 100,
        "confidence": 3,
        "checkins": [],
    }
    goal.update(overrides)
    return goal


def checkin(day, confidence, sessions=1, minutes=25):
    return {
        "checkin_id": f"CHK-{day:04d}",
        "session_date": f"2026-12-{day:02d}",
        "minutes": minutes,
        "sessions": sessions,
        "confidence_after": confidence,
        "completed": True,
        "note": "",
        "created_at": "2026-12-04T18:00:00Z",
    }


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = load_catalogue()

    def test_no_checkins_never_claims_a_trend(self):
        summary = summarise(goal_fixture(), NOW)
        self.assertEqual(summary["trend"], "not_enough_data")
        self.assertEqual(summary["data_status"], "none")
        self.assertEqual(summary["checkin_count"], 0)
        self.assertIsNone(summary["average_confidence"])
        self.assertEqual(summary["sessions_remaining"], 4)

    def test_one_checkin_withholds_average_confidence(self):
        summary = summarise(goal_fixture(checkins=[checkin(1, 2)]), NOW)
        self.assertEqual(summary["trend"], "single_checkin")
        self.assertEqual(summary["data_status"], "single_checkin")
        self.assertIsNone(summary["average_confidence"])
        self.assertEqual(summary["latest_confidence"], 2)

    def test_two_checkins_can_show_average_and_change(self):
        summary = summarise(
            goal_fixture(checkins=[checkin(1, 2), checkin(3, 4)]), NOW
        )
        self.assertEqual(summary["checkin_count"], 2)
        self.assertEqual(summary["average_confidence"], 3.0)
        self.assertEqual(summary["confidence_change"], 2)
        self.assertEqual(summary["data_status"], "enough_for_pattern")

    def test_completion_is_based_on_logged_sessions(self):
        summary = summarise(
            goal_fixture(checkins=[checkin(1, 3), checkin(2, 3), checkin(3, 3), checkin(4, 3)]),
            NOW,
        )
        self.assertEqual(summary["sessions_logged"], 4)
        self.assertEqual(summary["completion_percent"], 100)
        self.assertEqual(summary["trend"], "complete")

    def test_more_checkins_than_plan_are_capped_at_100_percent(self):
        summary = summarise(
            goal_fixture(checkins=[checkin(1, 3, sessions=3), checkin(2, 3, sessions=3)]),
            NOW,
        )
        self.assertEqual(summary["completion_percent"], 100)
        self.assertEqual(summary["sessions_logged"], 6)

    def test_sparse_data_disclaimer_is_present(self):
        summary = summarise(goal_fixture(), NOW)
        self.assertIn("does not", summary["disclaimer"])
        self.assertFalse(summary["ability_inference"])

    def test_next_action_without_checkins_starts_with_one(self):
        summary = summarise(goal_fixture(), NOW)
        action = next_action(goal_fixture(), summary, self.catalogue)
        self.assertEqual(action["rule_id"], "start_with_one_checkin")
        self.assertEqual(action["based_on"]["checkins"], 0)

    def test_low_self_reported_confidence_suggests_a_warmup(self):
        goal = goal_fixture(checkins=[checkin(1, 2)])
        summary = summarise(goal, NOW)
        action = next_action(goal, summary, self.catalogue)
        self.assertEqual(action["rule_id"], "low_confidence_warmup")
        self.assertLessEqual(action["minutes"], 15)

    def test_behind_pace_suggests_a_shorter_session(self):
        goal = goal_fixture(checkins=[checkin(1, 3), checkin(2, 3)])
        later = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
        summary = summarise(goal, later)
        action = next_action(goal, summary, self.catalogue)
        self.assertEqual(action["rule_id"], "reduce_next_session")
        self.assertLess(action["minutes"], goal["session_minutes"])

    def test_goal_met_asks_for_a_reflection(self):
        goal = goal_fixture(
            checkins=[checkin(1, 3), checkin(2, 3), checkin(3, 3), checkin(4, 3)]
        )
        summary = summarise(goal, NOW)
        action = next_action(goal, summary, self.catalogue)
        self.assertEqual(action["rule_id"], "close_week")
        self.assertIn("reflection", action["action"].lower())


if __name__ == "__main__":
    unittest.main()
