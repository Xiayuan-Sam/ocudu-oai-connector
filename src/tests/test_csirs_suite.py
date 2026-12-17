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

    def evaluate(self, gnb, name="csirs_baseline", ri=1, state="PASS"):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "ue.log").write_text(f"DL Chan: SSB 0 RI {ri} CQI 15 CSI-RS RSRP -24 dBm\n")
            (d / "gnb.log").write_text(gnb)
            return csirs_suite.apply_csirs_check(
                {"state": state, "reason": "original" if state != "PASS" else ""}, self._case(name), d)

    def test_type_ii_requires_selection_and_subsequent_report(self):
        name = "csirs_4port_type2_codebook"
        wait = "[DU-MNG ] ue=0: Configuring the Type-I codebook. Cause: UE capabilities have not been decoded yet\n"
        reject = "[DU-MNG ] ue=0: Configuring the Type-I codebook. Cause: UE does not support the Type-II codebook\n"
        select = "[DU-MNG ] ue=0: Configuring the Type-II codebook\n"
        report = "[PHY ] PUSCH: rnti=0x4601 csi1=001111\n"
        self.assertEqual(self.evaluate(wait + select + report, name)["state"], "PASS")
        for trace in (report, wait + report, report + select, select + reject + report,
                      select + report.replace("PUSCH", "PUCCH")):
            self.assertEqual(self.evaluate(trace, name)["state"], "INCOMPLETE")
        result = self.evaluate(wait + reject + report, name)
        self.assertIn("UE does not support the Type-II codebook", result["reason"])
        self.assertEqual(self.evaluate(reject + report, name, state="FAIL")["reason"], "original")

    def test_invalid_payloads_count_in_ratio_and_disabled_check(self):
        valid = "[PHY ] PUCCH: rnti=0x4601 csi1=1111\n"
        invalid = "[PHY ] PUSCH: rnti=0x4601 csi1=2222\n"
        result = self.evaluate(valid + invalid * 9)
        self.assertEqual(result["state"], "INCOMPLETE")
        check = result["csirs_check"]
        self.assertEqual((check["gnb_csi1_nonzero"], check["gnb_csi1_total"], check["gnb_csi1_invalid"]),
                         (1, 10, 9))
        self.assertEqual(check["gnb_csi1_active_invalid"], 9)
        result = self.evaluate(valid * 4 + "[RRC ] DCCH DL rrcRelease\n" + invalid)
        self.assertEqual(result["state"], "PASS")
        self.assertEqual(result["csirs_check"]["gnb_csi1_transition_invalid"], 1)
        self.assertEqual(self.evaluate(valid + invalid.replace("2222", "1122"))["state"], "INCOMPLETE")
        self.assertEqual(self.evaluate(valid + invalid.replace("2222", "1112"))["state"], "INCOMPLETE")
        self.assertEqual(self.evaluate(valid + invalid.replace("2222", ""))["state"], "INCOMPLETE")
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "gnb.log").write_text(invalid)
            self.assertFalse(csirs_suite.check_csirs_detection(self._case("csirs_disabled"), d)["ok"])

    def test_report_must_reach_the_requested_channel_during_active_operation(self):
        setup = "[RRC ] CCCH DL rrcSetup\n"
        connected = "[RRC ] DCCH UL rrcReconfigurationComplete\n"
        report = "[PHY ] PUCCH: csi1=1111\n"
        self.assertEqual(self.evaluate(setup + report + connected)["state"], "INCOMPLETE")
        self.assertEqual(self.evaluate(setup + connected + report)["state"], "PASS")
        self.assertEqual(self.evaluate(report.replace("PUCCH", "PUSCH"))["state"], "INCOMPLETE")

    def test_rank_restriction(self):
        report = "[PHY ] PUCCH: csi1=1111\n"
        self.assertEqual(self.evaluate(report, "csirs_4port_max_rank_2", ri=4)["state"], "INCOMPLETE")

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
