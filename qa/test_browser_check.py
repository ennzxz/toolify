"""Offline fixture registration tests; no Playwright/browser/network required."""
import copy
import json
from pathlib import Path
import unittest

from browser_check import numeric_cases


class NumericCasesTest(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(
            (Path(__file__).parent / "functional_cases.json").read_text(encoding="utf-8")
        )

    def test_includes_all_numeric_rows_without_inflating_tool_count(self):
        cases = numeric_cases(self.fixture)
        self.assertEqual(len(cases), len(self.fixture["cases"]) + len(self.fixture["additional_scenarios"]))
        self.assertEqual({c["id"] for c in cases}, {c["id"] for c in self.fixture["cases"]})
        self.assertEqual(len(cases), len({(c["id"], c["scenario"]) for c in cases}))

    def test_french_decimal_inputs_and_independent_expected_values(self):
        cases = {c["scenario"]: c for c in numeric_cases(self.fixture)
                 if c["id"] == "24-1" and c["scenario"] != "baseline"}
        expected = {
            "decimal-point": ("1.5 ; 2.5", 2),
            "decimal-comma": ("1,5 ; 2,5", 2),
            "grouped-u202f": ("1\u202f000,5 ; 2\u202f000,5", 1500.5),
            "grouped-u00a0": ("1\u00a0000,5 ; 2\u00a0000,5", 1500.5),
            "ungrouped-control": ("1000,5 ; 2000,5", 1500.5),
        }
        for scenario, (value, result) in expected.items():
            with self.subTest(scenario=scenario):
                self.assertEqual(cases[scenario]["fields"]["Série"], value)
                self.assertEqual(cases[scenario]["expected"], result)
                self.assertEqual(cases[scenario]["button"], "Calculer →")
                self.assertEqual(cases[scenario]["tolerance"], 0.00001)

    def test_historical_outputs_cannot_change_assertion(self):
        changed = copy.deepcopy(self.fixture)
        for case in changed["additional_scenarios"]:
            case.update(observed=99999, status="pass", note="historical", tested_on="1900-01-01")
        self.assertEqual(numeric_cases(self.fixture), numeric_cases(changed))
        self.assertTrue(all(not {"observed", "status", "note", "tested_on"} & c.keys()
                            for c in numeric_cases(changed)))

    def test_duplicate_scenario_rejected(self):
        self.fixture["additional_scenarios"].append(self.fixture["additional_scenarios"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            numeric_cases(self.fixture)

    def test_missing_additional_section_rejected(self):
        del self.fixture["additional_scenarios"]
        with self.assertRaises(KeyError):
            numeric_cases(self.fixture)

    def test_unknown_base_rejected(self):
        self.fixture["additional_scenarios"][0]["id"] = "nonexistent"
        with self.assertRaisesRegex(ValueError, "No matching"):
            numeric_cases(self.fixture)


if __name__ == "__main__":
    unittest.main()
