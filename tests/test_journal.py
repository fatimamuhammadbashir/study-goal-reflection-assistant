import unittest

from src.journal import analyse_journal
from src.taxonomy import load_catalogue
from tests.helpers import JOURNAL


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = load_catalogue()

    def test_detects_retrieval_focus_and_clear_confidence(self):
        result = analyse_journal(JOURNAL, self.catalogue)
        self.assertEqual(result["focus_area_id"], "retrieval_practice")
        self.assertEqual(result["focus_confidence"], "clear")
        self.assertEqual(result["focus_scores"][0]["focus_area_id"], "retrieval_practice")

    def test_detects_low_confidence_barrier(self):
        result = analyse_journal(JOURNAL, self.catalogue)
        barrier_ids = [item["id"] for item in result["barriers"]]
        self.assertIn("low_confidence", barrier_ids)
        self.assertNotIn("materials", barrier_ids)

    def test_detects_writing_focus(self):
        text = (
            "My essay draft is still only an outline. I want to write one rough "
            "section without editing every sentence, then revise it later."
        )
        result = analyse_journal(text, self.catalogue)
        self.assertEqual(result["focus_area_id"], "writing")
        self.assertEqual(result["focus_scores"][0]["focus_area_id"], "writing")

    def test_returns_none_when_no_area_matches(self):
        result = analyse_journal(
            "The weather was quiet and I walked to the library before lunch.", self.catalogue
        )
        self.assertIsNone(result["focus_area_id"])
        self.assertEqual(result["focus_confidence"], "none")

    def test_ambiguous_tie_withholds_single_focus(self):
        result = analyse_journal(
            "I need to revise for the exam and write an essay this week.",
            self.catalogue,
        )
        self.assertEqual(result["focus_confidence"], "ambiguous")
        self.assertIsNone(result["focus_area_id"])

    def test_extracts_at_most_four_signal_sentences(self):
        result = analyse_journal(JOURNAL, self.catalogue)
        self.assertLessEqual(len(result["signals"]), 4)
        self.assertGreaterEqual(len(result["signals"]), 1)

    def test_never_returns_an_ability_judgement(self):
        result = analyse_journal(JOURNAL, self.catalogue)
        dumped = str(result).lower()
        for forbidden in ("intelligence", "ability score", "aptitude", "predicted grade"):
            self.assertNotIn(forbidden, dumped)
        self.assertIn("not an assessment", result["note"].lower())

    def test_limited_time_barrier_is_detected(self):
        result = analyse_journal(
            "I am busy with work and only have limited time for reading this week.",
            self.catalogue,
        )
        self.assertIn("limited_time", [item["id"] for item in result["barriers"]])


if __name__ == "__main__":
    unittest.main()
