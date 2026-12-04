import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout

from src.cli import main
from tests.helpers import JOURNAL, WEEK_START


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.store = self.temporary.name

    def run_cli(self, *args):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(["--store", self.store, *args])
        return code, buffer.getvalue()

    def test_samples_command(self):
        code, output = self.run_cli("samples")
        self.assertEqual(code, 0)
        self.assertGreaterEqual(len(json.loads(output)["samples"]), 3)

    def test_propose_command(self):
        code, output = self.run_cli(
            "propose",
            "--text",
            JOURNAL,
            "--available-minutes",
            "180",
            "--session-minutes",
            "25",
            "--confidence",
            "2",
            "--week-start",
            WEEK_START,
        )
        self.assertEqual(code, 0)
        proposal = json.loads(output)
        self.assertEqual(proposal["goal"]["focus_area_id"], "retrieval_practice")
        self.assertEqual(proposal["goal"]["planned_sessions"], 2)

    def test_confirm_checkin_and_summary_commands(self):
        code, output = self.run_cli(
            "confirm",
            "--text",
            JOURNAL,
            "--outcome",
            "Complete the plan",
            "--available-minutes",
            "180",
            "--session-minutes",
            "25",
            "--confidence",
            "2",
            "--week-start",
            WEEK_START,
        )
        self.assertEqual(code, 0)
        goal_id = json.loads(output)["goal"]["goal_id"]
        code, output = self.run_cli(
            "checkin",
            goal_id,
            "--minutes",
            "25",
            "--confidence",
            "3",
            "--note",
            "One session.",
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["summary"]["checkin_count"], 1)
        code, output = self.run_cli("summary", goal_id)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["summary"]["sessions_logged"], 1)

    def test_list_and_show_commands(self):
        self.run_cli(
            "confirm",
            "--text",
            JOURNAL,
            "--outcome",
            "Complete the plan",
            "--available-minutes",
            "180",
            "--session-minutes",
            "25",
            "--confidence",
            "2",
            "--week-start",
            WEEK_START,
        )
        code, output = self.run_cli("list")
        self.assertEqual(code, 0)
        goals = json.loads(output)["goals"]
        self.assertEqual(len(goals), 1)
        code, output = self.run_cli("show", goals[0]["goal_id"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["goal"]["goal_id"], goals[0]["goal_id"])

    def test_short_journal_returns_error(self):
        code, output = self.run_cli("propose", "--text", "Too short.")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(output)["error"]["type"], "validation_error")


if __name__ == "__main__":
    unittest.main()
