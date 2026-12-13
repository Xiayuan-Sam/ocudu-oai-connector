#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Offline unit tests for the SSB conformance suite and OCUDU-unsupported ledger."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import derive
import ssb_suite


class SsbInventoryTests(unittest.TestCase):
    def test_runnable_cases_are_unique_and_plannable(self):
        names = [c["name"] for c in ssb_suite.RUNNABLE_CASES]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 25)
        for case in ssb_suite.RUNNABLE_CASES:
            self.assertIn(case["expect"], ("attach", "barred"))
            plan = ssb_suite.build_plan(case)
            self.assertNotIn("error", plan, f"{case['name']} failed to plan: {plan.get('error')}")
            self.assertLessEqual(plan["srate"], derive.MAX_RATE)

    def test_unsupported_ledger_is_well_formed_and_disjoint(self):
        runnable = {c["name"] for c in ssb_suite.RUNNABLE_CASES}
        names = [u["name"] for u in ssb_suite.OCUDU_UNSUPPORTED]
        self.assertEqual(len(names), len(set(names)))
        self.assertFalse(runnable & set(names))
        self.assertGreaterEqual(len(names), 10)
        for u in ssb_suite.OCUDU_UNSUPPORTED:
            for key in ("name", "dimension", "spec_ref", "ocudu_ref", "reason"):
                self.assertTrue(u.get(key), f"missing {key} in {u}")


class SsbBarredVerdictTests(unittest.TestCase):
    def _make_case(self):
        return next(c for c in ssb_suite.RUNNABLE_CASES if c["expect"] == "barred")

    def test_barred_passes_when_ue_rejects_cell_without_prach(self):
        case = self._make_case()
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "gnb.stdout").write_text("Cell pci=1, bw=20 MHz, 1T1R, dl_arfcn=632628 (n78), dl_freq=3489.42 MHz\n")
            (d / "gnb.log").write_text("SSB derived parameters for cell: 1\n")
            (d / "ue.log").write_text("[MAC] Cell is barred. Going back to sync mode.\n")
            v = ssb_suite._barred_verdict(case, d, True, [0, 0], {"ssb": 0}, {"k_ssb": 0}, {"band": 78})
        self.assertEqual(v["state"], "PASS")

    def test_barred_fails_when_ue_ignores_barring_and_sends_prach(self):
        case = self._make_case()
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "gnb.stdout").write_text("Cell pci=1, bw=20 MHz, 1T1R, dl_arfcn=632628 (n78), dl_freq=3489.42 MHz\n")
            (d / "gnb.log").write_text("SSB derived parameters for cell: 1\nPRACH: preamble=1\n")
            (d / "ue.log").write_text("[MAC] Cell is barred.\n")
            v = ssb_suite._barred_verdict(case, d, True, [0, 0], {"ssb": 0}, {"k_ssb": 0}, {"band": 78})
        self.assertEqual(v["state"], "INCOMPLETE")
        self.assertIn("PRACH", v["reason"])

    def test_report_writes_runnable_and_unsupported_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            sample = [{
                "case": "ssb_case_c_baseline", "dimension": "pattern_case",
                "run": {"band": 78, "bandwidth_mhz": 20, "scs_khz": 30, "antennas": "1T1R"},
                "cell": {"k_ssb": 0, "offset_to_point_a": 0},
                "state": "PASS", "reason": "", "note": "baseline",
            }]
            ssb_suite.report(sample, d)
            text = (d / "ssb_report.md").read_text()
        self.assertIn("ssb_case_c_baseline", text)
        self.assertIn("3GPP SSB Cases OCUDU Cannot Run", text)
        self.assertIn("ssb_mixed_numerology", text)
        self.assertIn("ssb_fr2_index_8_to_63", text)


if __name__ == "__main__":
    unittest.main()
