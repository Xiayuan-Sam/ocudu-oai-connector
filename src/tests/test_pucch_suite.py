#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Offline unit tests for the PUCCH conformance suite and OCUDU-unsupported ledger."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import derive
import pucch_suite


class PucchInventoryTests(unittest.TestCase):
    def test_runnable_cases_are_unique_and_plannable(self):
        names = [c["name"] for c in pucch_suite.RUNNABLE_CASES]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 40)
        for case in pucch_suite.RUNNABLE_CASES:
            plan = pucch_suite.build_plan(case)
            self.assertNotIn("error", plan, f"{case['name']} failed to plan: {plan.get('error')}")
            self.assertLessEqual(plan["srate"], derive.MAX_RATE)

    def test_unsupported_ledger_is_well_formed_and_disjoint(self):
        runnable = {c["name"] for c in pucch_suite.RUNNABLE_CASES}
        names = [u["name"] for u in pucch_suite.OCUDU_UNSUPPORTED]
        self.assertEqual(len(names), len(set(names)))
        self.assertFalse(runnable & set(names))
        self.assertGreaterEqual(len(names), 10)
        for u in pucch_suite.OCUDU_UNSUPPORTED:
            for key in ("name", "dimension", "spec_ref", "ocudu_ref", "reason"):
                self.assertTrue(u.get(key), f"missing {key} in {u}")

    def test_report_writes_runnable_and_unsupported_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            sample = [{
                "case": "pucch_baseline", "dimension": "baseline",
                "run": {"band": 78, "bandwidth_mhz": 20, "scs_khz": 30, "antennas": "1T1R"},
                "state": "PASS", "reason": "", "note": "baseline",
            }]
            pucch_suite.report(sample, d)
            text = (d / "pucch_report.md").read_text()
        self.assertIn("pucch_baseline", text)
        self.assertIn("3GPP PUCCH Cases OCUDU Cannot Run", text)
        self.assertIn("pucch_semistatic_harq_ack_codebook", text)
        self.assertIn("pucch_group_and_sequence_hopping", text)


if __name__ == "__main__":
    unittest.main()
