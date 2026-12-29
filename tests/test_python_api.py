"""Offline unit tests for the blood-rrule Python wrapper and RFC 5545 vectors."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import blood_rrule  # noqa: E402


VECTORS_PATH = ROOT / "tests" / "rfc5545_vectors.json"


class TestVectorSchema(unittest.TestCase):
    def test_vector_count_and_schema(self) -> None:
        vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(vectors), 12)
        required = {"id", "rfc_ref", "description", "dtstart", "rrule", "valid", "expected"}
        seen_ids: set[str] = set()
        for vec in vectors:
            self.assertEqual(set(vec.keys()), required)
            self.assertNotIn(vec["id"], seen_ids)
            seen_ids.add(vec["id"])
            self.assertIsInstance(vec["valid"], bool)
            self.assertIsInstance(vec["expected"], list)
            if vec["valid"]:
                self.assertTrue(vec["expected"])
            else:
                self.assertEqual(vec["expected"], [])


class TestPythonWrapper(unittest.TestCase):
    def test_public_api_exports(self) -> None:
        for name in ("RRuleError", "parse", "validate", "expand", "load_library"):
            self.assertTrue(hasattr(blood_rrule, name))

    def test_parse_valid_vectors(self) -> None:
        vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
        for vec in vectors:
            if vec["valid"]:
                parsed = blood_rrule.parse(vec["rrule"])
                self.assertIn("FREQ", parsed)
                self.assertIn(parsed["FREQ"], {"DAILY", "WEEKLY", "MONTHLY", "YEARLY"})
                self.assertTrue(blood_rrule.validate(vec["rrule"]))
            else:
                with self.assertRaises(blood_rrule.RRuleError):
                    blood_rrule.parse(vec["rrule"])
                self.assertFalse(blood_rrule.validate(vec["rrule"]))

    def test_parse_rrule_prefix(self) -> None:
        parsed = blood_rrule.parse("RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE,FR;COUNT=6")
        self.assertEqual(parsed["FREQ"], "WEEKLY")
        self.assertEqual(parsed["INTERVAL"], 2)
        self.assertEqual(parsed["BYDAY"], ["MO", "WE", "FR"])
        self.assertEqual(parsed["COUNT"], 6)
        self.assertEqual(parsed["WKST"], "MO")

    def test_parse_invalid_edge_cases(self) -> None:
        bad_rules = [
            "",
            "RRULE:",
            "FREQ=HOURLY",
            "FREQ=DAILY;INTERVAL=0",
            "FREQ=DAILY;COUNT=abc",
            "FREQ=DAILY;UNTIL=bad-date",
            "FREQ=WEEKLY;BYDAY=XX",
            "FREQ=MONTHLY;BYMONTHDAY=0",
            "FREQ=MONTHLY;BYMONTHDAY=32",
            "FREQ=YEARLY;BYMONTH=13",
            "FREQ=WEEKLY;WKST=ZZ",
            "FREQ=DAILY;UNKNOWN=1",
        ]
        for rule in bad_rules:
            with self.subTest(rule=rule):
                with self.assertRaises(blood_rrule.RRuleError):
                    blood_rrule.parse(rule)

    def test_expand_rejects_invalid_args(self) -> None:
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand("FREQ=DAILY;COUNT=1", "20260101", max_count=0)
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand("FREQ=DAILY;COUNT=1", "20260101", buf_size=0)


if __name__ == "__main__":
    unittest.main()
