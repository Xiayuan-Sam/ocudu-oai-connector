#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Offline unit tests for the CSI-RS conformance suite and OCUDU-unsupported ledger."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import csirs_suite
import derive


class CsirsInventoryTests(unittest.TestCase):
    def test_runnable_cases_are_unique_and_plannable(self):
        names = [c["name"] for c in csirs_suite.RUNNABLE_CASES]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 35)
        for case in csirs_suite.RUNNABLE_CASES:
            plan = csirs_suite.build_plan(case)
            self.assertNotIn("error", plan, f"{case['name']} failed to plan: {plan.get('error')}")
            self.assertLessEqual(plan["srate"], derive.MAX_RATE)

    def test_unsupported_ledger_is_well_formed_and_disjoint(self):
        runnable = {c["name"] for c in csirs_suite.RUNNABLE_CASES}
        names = [u["name"] for u in csirs_suite.OCUDU_UNSUPPORTED]
        self.assertEqual(len(names), len(set(names)))
        self.assertFalse(runnable & set(names))
        self.assertGreaterEqual(len(names), 12)
        for u in csirs_suite.OCUDU_UNSUPPORTED:
            for key in ("name", "dimension", "spec_ref", "ocudu_ref", "reason"):
                self.assertTrue(u.get(key), f"missing {key} in {u}")

    def test_report_writes_runnable_and_unsupported_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            sample = [{
                "case": "csirs_baseline", "dimension": "baseline",
                "run": {"band": 78, "bandwidth_mhz": 20, "scs_khz": 30, "antennas": "1T1R"},
                "state": "PASS", "reason": "", "note": "baseline",
            }]
            csirs_suite.report(sample, d)
            text = (d / "csirs_report.md").read_text()
        self.assertIn("csirs_baseline", text)
        self.assertIn("3GPP CSI-RS Cases OCUDU Cannot Run", text)
        self.assertIn("csirs_subband_cqi_and_pmi", text)
        self.assertIn("csirs_cdm_4_and_8_and_td_cdm", text)


if __name__ == "__main__":
    unittest.main()
