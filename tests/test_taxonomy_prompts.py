import json
import tempfile
import unittest
from pathlib import Path

from src.errors import ValidationError
from src.prompts import load_prompts
from src.taxonomy import load_catalogue


class CatalogueTests(unittest.TestCase):
    def test_loads_reviewed_areas_and_barriers(self):
        catalogue = load_catalogue()
        self.assertGreaterEqual(len(catalogue.areas), 6)
        self.assertIn("retrieval_practice", catalogue.area_ids())
        self.assertEqual(catalogue.area("retrieval_practice")["name"], "Retrieval practice")
        self.assertGreaterEqual(len(catalogue.barriers), 4)

    def test_unknown_area_raises_validation_error(self):
        catalogue = load_catalogue()
        with self.assertRaisesRegex(ValidationError, "focus area"):
            catalogue.area("not-a-real-area")

    def test_duplicate_area_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw = json.loads(
                (Path("data") / "focus_areas.json").read_text(encoding="utf-8")
            )
            raw["areas"].append(raw["areas"][0])
            path = Path(temporary) / "focus.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "Duplicate"):
                load_catalogue(path)

    def test_missing_area_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw = json.loads(
                (Path("data") / "focus_areas.json").read_text(encoding="utf-8")
            )
            del raw["areas"][0]["default_action"]
            path = Path(temporary) / "focus.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "default_action"):
                load_catalogue(path)


class PromptBankTests(unittest.TestCase):
    def test_loads_three_phases_and_selects_for_focus(self):
        bank = load_prompts()
        self.assertGreaterEqual(len(bank.prompts), 20)
        selected = bank.select(
            focus_area_id="retrieval_practice",
            barrier_ids=["low_confidence"],
            confidence=2,
            phases=["plan"],
            limit=3,
        )
        self.assertEqual(len(selected), 3)
        self.assertTrue(all(item["phase"] == "plan" for item in selected))
        self.assertTrue(any("focus" in " ".join(item["match_reasons"]) for item in selected))

    def test_selects_checkin_and_reflect_prompts(self):
        bank = load_prompts()
        selected = bank.select(
            focus_area_id="writing",
            barrier_ids=[],
            confidence=4,
            phases=["checkin", "reflect"],
            limit=5,
        )
        self.assertEqual({item["phase"] for item in selected}, {"checkin", "reflect"})
        self.assertLessEqual(len(selected), 5)

    def test_duplicate_prompt_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw = json.loads(
                (Path("data") / "prompts.json").read_text(encoding="utf-8")
            )
            raw["prompts"].append(raw["prompts"][0])
            path = Path(temporary) / "prompts.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "Duplicate"):
                load_prompts(path)

    def test_invalid_phase_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            raw = json.loads(
                (Path("data") / "prompts.json").read_text(encoding="utf-8")
            )
            raw["prompts"][0]["phase"] = "someday"
            path = Path(temporary) / "prompts.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "invalid phase"):
                load_prompts(path)


if __name__ == "__main__":
    unittest.main()
