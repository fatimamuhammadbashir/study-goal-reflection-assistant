import json
import tempfile
import unittest
from pathlib import Path

from src.errors import NotFoundError, StorageError
from src.storage import GoalStore


def goal(goal_id="GOAL-20261204-180000-ABCDEF", updated="2026-12-04T18:00:00Z"):
    return {
        "schema_version": "1.0",
        "goal_id": goal_id,
        "created_at": "2026-12-04T18:00:00Z",
        "updated_at": updated,
        "status": "active",
        "week_start": "2026-12-01",
        "focus_area_id": "retrieval_practice",
        "focus_area_name": "Retrieval practice",
        "title": "Retrieval practice",
        "outcome": "Complete the plan",
        "planned_sessions": 2,
        "session_minutes": 25,
        "planned_minutes": 50,
        "available_minutes": 180,
        "confidence": 2,
        "success_criteria": [],
        "assumptions": [],
        "journal": {},
        "checkins": [],
    }


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.store = GoalStore(self.temporary.name)

    def test_saves_and_loads_a_goal(self):
        saved = self.store.save(goal())
        self.assertTrue(saved.is_file())
        loaded = self.store.load("GOAL-20261204-180000-ABCDEF")
        self.assertEqual(loaded["title"], "Retrieval practice")

    def test_rejects_invalid_goal_id_on_save(self):
        with self.assertRaisesRegex(StorageError, "Goal ID"):
            self.store.save(goal(goal_id="../../escape"))

    def test_rejects_invalid_goal_id_on_load(self):
        with self.assertRaises(NotFoundError):
            self.store.load("../../escape")

    def test_missing_goal_is_not_found(self):
        with self.assertRaises(NotFoundError):
            self.store.load("GOAL-20261204-180000-FFFFFF")

    def test_lists_newest_updated_first(self):
        self.store.save(goal(updated="2026-12-04T18:00:00Z"))
        self.store.save(
            goal(goal_id="GOAL-20261204-180001-ABCDEF", updated="2026-12-04T19:00:00Z")
        )
        goals = self.store.list_goals()
        self.assertEqual(goals[0]["goal_id"], "GOAL-20261204-180001-ABCDEF")

    def test_corrupt_file_is_skipped_by_listing(self):
        self.store.save(goal())
        (Path(self.temporary.name) / "GOAL-20261204-180001-ABCDEF.json").write_text(
            "{broken", encoding="utf-8"
        )
        goals = self.store.list_goals()
        self.assertEqual(len(goals), 1)

    def test_counts_goals_and_checkins(self):
        first = goal()
        first["checkins"] = [{"checkin_id": "CHK-0001"}, {"checkin_id": "CHK-0002"}]
        self.store.save(first)
        self.assertEqual(self.store.count_goals(), 1)
        self.assertEqual(self.store.count_checkins(), 2)

    def test_saved_goal_json_has_no_raw_journal_text(self):
        self.store.save(goal())
        text = (
            Path(self.temporary.name) / "GOAL-20261204-180000-ABCDEF.json"
        ).read_text(encoding="utf-8")
        self.assertNotIn("journal_text", text)

    def test_rejects_invalid_list_limit(self):
        with self.assertRaises(StorageError):
            self.store.list_goals(limit=0)


if __name__ == "__main__":
    unittest.main()
