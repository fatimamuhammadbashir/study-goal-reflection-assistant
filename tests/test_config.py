import copy
import json
import tempfile
import unittest
from pathlib import Path

from src.config import load_config, validate_config
from src.errors import ValidationError


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.valid = load_config()

    def test_loads_valid_config(self):
        self.assertEqual(self.valid["version"], "1.0")
        self.assertEqual(self.valid["planning"]["max_sessions"], 6)
        self.assertEqual(self.valid["input"]["max_journal_characters"], 4000)

    def test_rejects_missing_required_section(self):
        payload = copy.deepcopy(self.valid)
        del payload["planning"]
        with self.assertRaisesRegex(ValidationError, "planning"):
            validate_config(payload)

    def test_rejects_inverted_journal_bounds(self):
        payload = copy.deepcopy(self.valid)
        payload["input"]["min_journal_characters"] = 5000
        with self.assertRaisesRegex(ValidationError, "min_journal_characters"):
            validate_config(payload)

    def test_rejects_default_outside_available_range(self):
        payload = copy.deepcopy(self.valid)
        payload["planning"]["default_available_minutes"] = 5
        with self.assertRaises(ValidationError):
            validate_config(payload)

    def test_rejects_bad_buffer_ratio(self):
        payload = copy.deepcopy(self.valid)
        payload["planning"]["buffer_ratio"] = 1.8
        with self.assertRaisesRegex(ValidationError, "buffer_ratio"):
            validate_config(payload)

    def test_rejects_session_option_outside_range(self):
        payload = copy.deepcopy(self.valid)
        payload["planning"]["session_minute_options"] = [10, 25]
        with self.assertRaises(ValidationError):
            validate_config(payload)

    def test_rejects_confidence_cap_above_max_sessions(self):
        payload = copy.deepcopy(self.valid)
        payload["planning"]["confidence_caps"]["5"] = 99
        with self.assertRaisesRegex(ValidationError, "confidence_caps"):
            validate_config(payload)

    def test_rejects_blank_goal_directory(self):
        payload = copy.deepcopy(self.valid)
        payload["storage"]["goals_dir"] = "  "
        with self.assertRaises(ValidationError):
            validate_config(payload)

    def test_reports_invalid_json_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.json"
            path.write_text("{bad", encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "not valid JSON"):
                load_config(path)


if __name__ == "__main__":
    unittest.main()
