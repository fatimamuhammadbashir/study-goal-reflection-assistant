import unittest

from src.config import load_config
from src.errors import ValidationError
from src.journal import analyse_journal
from src.planner import (
    build_proposal,
    validate_editable_goal,
    validate_proposal_input,
)
from src.prompts import load_prompts
from src.taxonomy import load_catalogue
from tests.helpers import JOURNAL, WEEK_START, clean_payload


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        self.catalogue = load_catalogue()
        self.prompts = load_prompts()

    def proposal(self, **overrides):
        payload = validate_proposal_input(clean_payload(**overrides), self.config)
        journal = analyse_journal(payload["journal_text"], self.catalogue)
        return build_proposal(
            config=self.config,
            catalogue=self.catalogue,
            prompt_bank=self.prompts,
            payload=payload,
            journal=journal,
        )

    def test_proposal_caps_low_confidence_at_two_sessions(self):
        proposal = self.proposal(confidence=2)
        self.assertEqual(proposal["goal"]["planned_sessions"], 2)
        self.assertEqual(proposal["goal"]["planned_minutes"], 50)
        self.assertEqual(proposal["planning"]["confidence_cap_sessions"], 2)
        self.assertLessEqual(
            proposal["goal"]["planned_minutes"], proposal["goal"]["available_minutes"]
        )

    def test_proposal_uses_journal_focus(self):
        proposal = self.proposal()
        self.assertEqual(proposal["goal"]["focus_area_id"], "retrieval_practice")
        self.assertEqual(proposal["goal"]["focus_source"], "journal_cue")
        self.assertEqual(len(proposal["prompts"]), 3)

    def test_user_selected_focus_overrides_a_different_journal_cue(self):
        proposal = self.proposal(focus_area_id="exam_review")
        self.assertEqual(proposal["goal"]["focus_area_id"], "exam_review")
        self.assertEqual(proposal["goal"]["focus_source"], "user_selected")

    def test_proposal_requires_a_focus_when_journal_is_neutral(self):
        with self.assertRaisesRegex(ValidationError, "focus area"):
            self.proposal(
                journal_text="The weather was quiet and I walked to the library before lunch."
            )

    def test_short_journal_is_rejected(self):
        with self.assertRaisesRegex(ValidationError, "at least"):
            validate_proposal_input(clean_payload(journal_text="Too short."), self.config)

    def test_session_must_be_from_configured_options(self):
        with self.assertRaisesRegex(ValidationError, "session length"):
            validate_proposal_input(clean_payload(session_minutes=17), self.config)

    def test_available_time_must_fit_one_session(self):
        with self.assertRaisesRegex(ValidationError, "shorter than one session"):
            self.proposal(available_minutes=45, session_minutes=60, confidence=5)

    def test_confirm_rejects_workload_above_available_minutes(self):
        payload = {
            **clean_payload(),
            "title": "Too much",
            "outcome": "Finish everything",
            "planned_sessions": 5,
            "session_minutes": 45,
            "available_minutes": 60,
            "confidence": 5,
        }
        with self.assertRaisesRegex(ValidationError, "exceed the available minutes"):
            validate_editable_goal(payload, self.config)

    def test_confirm_rejects_long_title_and_outcome(self):
        base = {
            **clean_payload(),
            "title": "A" * 121,
            "outcome": "Valid outcome",
            "planned_sessions": 2,
        }
        with self.assertRaisesRegex(ValidationError, "title"):
            validate_editable_goal(base, self.config)
        base["title"] = "Valid title"
        base["outcome"] = "B" * 401
        with self.assertRaisesRegex(ValidationError, "outcome"):
            validate_editable_goal(base, self.config)

    def test_success_criteria_are_process_based(self):
        proposal = self.proposal()
        criteria = proposal["goal"]["success_criteria"]
        self.assertIn("Log a check-in", criteria[1])
        self.assertNotIn("master", " ".join(criteria).lower())
        self.assertNotIn("succeed", " ".join(criteria).lower())

    def test_proposal_retains_only_derived_journal_fields(self):
        proposal = self.proposal()
        self.assertNotIn("journal_text", proposal)
        self.assertIn("signals", proposal["journal"])
        self.assertEqual(proposal["week_start"], WEEK_START)


if __name__ == "__main__":
    unittest.main()
