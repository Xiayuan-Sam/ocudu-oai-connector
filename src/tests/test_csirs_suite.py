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


class CsirsDetectionCheckTests(unittest.TestCase):
    def _case(self, name):
        return next(c for c in csirs_suite.RUNNABLE_CASES if c["name"] == name)

    def test_valid_csirs_and_disabled_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "ue.log").write_text(
                "    DL Chan: SSB 0 SINR 73.3 dB RSRP -9 dBm, RI 2 CQI 15 CSI-RS RSRP -24 dBm\n"
                "    DL Chan: SSB 0 SINR 74.0 dB RSRP -9 dBm, RI 2 CQI 15 CSI-RS RSRP -24 dBm\n"
            )
            (d / "gnb.log").write_text(
                "2026 [PHY     ] [I] [148.8] PUCCH: rnti=0x4601 format=2 prb=[11, 12) prb2=na symb=[4, 6) csi1=1111 sinr=49.8dB\n"
            )
            res = csirs_suite.apply_csirs_check({"state": "PASS", "reason": "", "checks": {}},
                                                self._case("csirs_2port_type1_tdd"), d)
            self.assertEqual(res["state"], "PASS")
            self.assertTrue(res["checks"]["CSI-RS detection"])
            self.assertEqual(res["csirs_check"]["max_ri"], 2)

            # Disabled case expects CQI: N/A and zero gnb csi1 reports.
            (d / "ue.log").write_text("    DL Chan: SSB 0 SINR 73.3 dB RSRP -9 dBm, RI 1 CQI: N/A\n")
            (d / "gnb.log").write_text("")
            dis = csirs_suite.apply_csirs_check({"state": "PASS", "reason": "", "checks": {}},
                                                self._case("csirs_disabled"), d)
            self.assertEqual(dis["state"], "PASS")
            self.assertTrue(dis["checks"]["CSI-RS detection"])

    def test_low_rsrp_cqi_or_wrong_2port_ri_downgrades_to_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "ue.log").write_text(
                "    DL Chan: SSB 0 SINR 73.3 dB RSRP -9 dBm, RI 1 CQI 3 CSI-RS RSRP -95 dBm\n"
            )
            (d / "gnb.log").write_text(
                "2026 [PHY     ] [I] [148.8] PUCCH: rnti=0x4601 format=2 csi1=0000 sinr=49.8dB\n"
            )
            res = csirs_suite.apply_csirs_check({"state": "PASS", "reason": "", "checks": {}},
                                                self._case("csirs_2port_type1_tdd"), d)
            self.assertEqual(res["state"], "INCOMPLETE")
            self.assertFalse(res["checks"]["CSI-RS detection"])
            self.assertIn("CSI-RS RSRP", res["reason"])
            self.assertIn("median CQI", res["reason"])
            self.assertIn("max RI 1 < expected 2", res["reason"])
            self.assertIn("no non-zero gNB CSI-Part1", res["reason"])


if __name__ == "__main__":
    unittest.main()
