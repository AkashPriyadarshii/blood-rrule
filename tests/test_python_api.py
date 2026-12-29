"""Offline unit tests for the blood-rrule Python wrapper and RFC 5545 vectors."""

from __future__ import annotations

import json
import os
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

    def test_vector_internal_consistency(self) -> None:
        vectors = {v["id"]: v for v in json.loads(VECTORS_PATH.read_text(encoding="utf-8"))}
        # Leap day yearly omits non-leap years per RFC 5545 section 3.3.10.
        self.assertEqual(
            vectors["yearly-leap-day"]["expected"],
            ["20240229", "20280229", "20320229"],
        )
        # daily-until description matches its UNTIL value (September 5, 1997).
        self.assertIn("September 5, 1997", vectors["daily-until"]["description"])
        self.assertIn("19970905", vectors["daily-until"]["rrule"])
        # weekly-5 id matches COUNT=5 and expected length 5.
        self.assertIn("weekly-5", vectors)
        self.assertEqual(len(vectors["weekly-5"]["expected"]), 5)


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
                self.assertTrue(blood_rrule.validate(vec["rrule"], allow_fallback=True))
            else:
                with self.assertRaises(blood_rrule.RRuleError):
                    blood_rrule.parse(vec["rrule"])
                self.assertFalse(blood_rrule.validate(vec["rrule"], allow_fallback=True))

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

    def test_rejects_unicode_digits_and_trailing_newlines(self) -> None:
        bad_rules = [
            "FREQ=DAILY;INTERVAL=\u00b2",  # '²'
            "FREQ=DAILY;COUNT=\u2461",     # '②'
            "FREQ=YEARLY;BYMONTH=\u00b2",  # '²'
            "FREQ=MONTHLY;BYMONTHDAY=\u2461",  # '②'
            "FREQ=WEEKLY;BYDAY=MO\n",
            "FREQ=WEEKLY;WKST=MO\n",
            "FREQ=DAILY;UNTIL=20260101\n",
        ]
        for rule in bad_rules:
            with self.subTest(rule=rule):
                with self.assertRaises(blood_rrule.RRuleError):
                    blood_rrule.parse(rule)

    def test_rejects_invalid_until_calendar_dates(self) -> None:
        bad_rules = [
            "FREQ=DAILY;UNTIL=20260230",
            "FREQ=DAILY;UNTIL=20261301",
            "FREQ=DAILY;UNTIL=20260101T259999Z",
            "FREQ=DAILY;UNTIL=00000101",
        ]
        for rule in bad_rules:
            with self.subTest(rule=rule):
                with self.assertRaises(blood_rrule.RRuleError):
                    blood_rrule.parse(rule)

    def test_rejects_duplicate_keys_and_i32_overflow(self) -> None:
        bad_rules = [
            "FREQ=DAILY;FREQ=WEEKLY",
            "FREQ=DAILY;INTERVAL=1;INTERVAL=2",
            "FREQ=DAILY;COUNT=1;COUNT=2",
            "FREQ=DAILY;INTERVAL=2147483648",
            "FREQ=DAILY;COUNT=9999999999",
        ]
        for rule in bad_rules:
            with self.subTest(rule=rule):
                with self.assertRaises(blood_rrule.RRuleError):
                    blood_rrule.parse(rule)

    def test_rejects_byday_ordinals_on_daily_and_weekly(self) -> None:
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.parse("FREQ=DAILY;BYDAY=1MO;COUNT=2")
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.parse("FREQ=WEEKLY;BYDAY=-1FR;COUNT=2")
        # Valid on MONTHLY and YEARLY
        self.assertEqual(
            blood_rrule.parse("FREQ=MONTHLY;BYDAY=1FR;COUNT=3")["BYDAY"],
            ["1FR"],
        )
        self.assertEqual(
            blood_rrule.parse("FREQ=YEARLY;BYDAY=-1FR;COUNT=2")["BYDAY"],
            ["-1FR"],
        )

    def test_validate_requires_explicit_allow_fallback(self) -> None:
        if blood_rrule._default_lib_path() is None:
            with self.assertRaises(FileNotFoundError):
                blood_rrule.validate("FREQ=DAILY;COUNT=1")
        self.assertTrue(blood_rrule.validate("FREQ=DAILY;COUNT=1", allow_fallback=True))
        self.assertFalse(blood_rrule.validate("FREQ=DAILY;COUNT=\u00b2", allow_fallback=True))

    def test_non_ascii_safety(self) -> None:
        self.assertFalse(blood_rrule.validate("FREQ=DAILY;COUNT=1\u00e9", allow_fallback=True))
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand("FREQ=DAILY;COUNT=1\u00e9", "20260101")
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand("FREQ=DAILY;COUNT=1", "20260101\u00e9")

    def test_expand_rejects_invalid_args(self) -> None:
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand("FREQ=DAILY;COUNT=1", "20260101", max_count=0)
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand("FREQ=DAILY;COUNT=1", "20260101", max_count=2_147_483_648)
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand("FREQ=DAILY;COUNT=1", "20260101", buf_size=0)


@unittest.skipUnless(
    os.environ.get("BLOOD_RRULE_LIB"),
    "BLOOD_RRULE_LIB not set; skipping live native librrule.so tests",
)
class TestNativeVectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lib_path = os.environ["BLOOD_RRULE_LIB"]
        cls.lib = blood_rrule.load_library(cls.lib_path)
        cls.vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))

    def test_all_14_rfc5545_vectors_live(self) -> None:
        self.assertEqual(len(self.vectors), 14)
        for vec in self.vectors:
            with self.subTest(vector=vec["id"]):
                if vec["valid"]:
                    self.assertTrue(
                        blood_rrule.validate(vec["rrule"], lib=self.lib),
                        f"expected valid for {vec['id']}: {vec['rrule']}",
                    )
                    actual = blood_rrule.expand(
                        vec["rrule"],
                        vec["dtstart"],
                        lib=self.lib,
                    )
                    self.assertEqual(actual, vec["expected"])
                else:
                    self.assertFalse(
                        blood_rrule.validate(vec["rrule"], lib=self.lib),
                        f"expected invalid for {vec['id']}: {vec['rrule']}",
                    )
                    with self.assertRaises(blood_rrule.RRuleError):
                        blood_rrule.expand(
                            vec["rrule"],
                            vec["dtstart"],
                            lib=self.lib,
                        )

    def test_native_edge_cases(self) -> None:
        self.assertFalse(blood_rrule.validate("", lib=self.lib))
        self.assertFalse(blood_rrule.validate("RRULE:", lib=self.lib))
        self.assertTrue(
            blood_rrule.validate(
                "RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE,FR;COUNT=6",
                lib=self.lib,
            )
        )
        self.assertEqual(
            blood_rrule.expand(
                "RRULE:FREQ=DAILY;COUNT=10",
                "19970902T090000Z",
                max_count=3,
                lib=self.lib,
            ),
            ["19970902T090000Z", "19970903T090000Z", "19970904T090000Z"],
        )
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand(
                "FREQ=DAILY;COUNT=5",
                "19970902T090000Z",
                buf_size=8,
                lib=self.lib,
            )
        with self.assertRaises(blood_rrule.RRuleError):
            blood_rrule.expand(
                "FREQ=DAILY;COUNT=2",
                "not-a-date",
                lib=self.lib,
            )


if __name__ == "__main__":
    unittest.main()
