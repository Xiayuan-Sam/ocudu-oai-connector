#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Offline unit tests for the SRS conformance suite and OCUDU-unsupported ledger."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import derive
import srs_suite


class SrsInventoryTests(unittest.TestCase):
    def test_runnable_cases_are_unique_and_plannable(self):
        names = [c["name"] for c in srs_suite.RUNNABLE_CASES]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 35)
        for case in srs_suite.RUNNABLE_CASES:
            plan = srs_suite.build_plan(case)
            self.assertNotIn("error", plan, f"{case['name']} failed to plan: {plan.get('error')}")
            self.assertLessEqual(plan["srate"], derive.MAX_RATE)

    def test_unsupported_ledger_is_well_formed_and_disjoint(self):
        runnable = {c["name"] for c in srs_suite.RUNNABLE_CASES}
        names = [u["name"] for u in srs_suite.OCUDU_UNSUPPORTED]
        self.assertEqual(len(names), len(set(names)))
        self.assertFalse(runnable & set(names))
        self.assertGreaterEqual(len(names), 10)
        for u in srs_suite.OCUDU_UNSUPPORTED:
            for key in ("name", "dimension", "spec_ref", "ocudu_ref", "reason"):
                self.assertTrue(u.get(key), f"missing {key} in {u}")

    def test_report_writes_runnable_and_unsupported_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            sample = [{
                "case": "srs_periodic_baseline", "dimension": "resource_type",
                "run": {"band": 78, "bandwidth_mhz": 20, "scs_khz": 30, "antennas": "1T1R"},
                "state": "PASS", "reason": "", "note": "periodic baseline",
            }]
            srs_suite.report(sample, d)
            text = (d / "srs_report.md").read_text()
        self.assertIn("srs_periodic_baseline", text)
        self.assertIn("3GPP SRS Cases OCUDU Cannot Run", text)
        self.assertIn("srs_frequency_hopping_bsrs_gt_0", text)
        self.assertIn("srs_semi_persistent_type", text)


class SrsDetectionCheckTests(unittest.TestCase):
    def _case(self, name):
        return next(c for c in srs_suite.RUNNABLE_CASES if c["name"] == name)

    def test_valid_srs_passes_and_disabled_requires_zero_detections(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "gnb.log").write_text(
                "2026 [PHY     ] [I] [164.7] SRS: sector_id=0 rnti=0x4601 crb=[5..45) re={[0, 4, 8]} "
                "symb=[13, 14) sequence_id=1 t_align=+0.0ns epre=-24.6dB rsrp=-24.6dB noise_var=-77.8dB doa=NA\n"
                "2026 [PHY     ] [I] [166.7] SRS: sector_id=0 rnti=0x4601 crb=[5..45) re={[0, 4, 8]} "
                "symb=[13, 14) sequence_id=1 t_align=-32.6ns epre=-24.6dB rsrp=-24.6dB noise_var=-77.9dB doa=NA\n"
            )
            ok_res = srs_suite.apply_srs_check({"state": "PASS", "reason": "", "checks": {}},
                                               self._case("srs_periodic_baseline"), d)
            self.assertEqual(ok_res["state"], "PASS")
            self.assertTrue(ok_res["checks"]["SRS detection"])
            self.assertAlmostEqual(ok_res["srs_check"]["median_snr_db"], 53.25, delta=0.1)

            # Disabled case must reject unexpected SRS detections.
            bad_dis = srs_suite.apply_srs_check({"state": "PASS", "reason": "", "checks": {}},
                                                self._case("srs_disabled_baseline"), d)
            self.assertEqual(bad_dis["state"], "INCOMPLETE")
            self.assertFalse(bad_dis["checks"]["SRS detection"])

            (d / "gnb.log").write_text("")
            ok_dis = srs_suite.apply_srs_check({"state": "PASS", "reason": "", "checks": {}},
                                               self._case("srs_disabled_baseline"), d)
            self.assertEqual(ok_dis["state"], "PASS")

    def test_low_snr_or_sequence_mismatch_downgrades_pass_to_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            # Wrong sequence: EPRE is strong (-24 dB) but coherent RSRP collapses (-45 dB -> SNR 5 dB, gap 21 dB).
            (d / "gnb.log").write_text(
                "2026 [PHY     ] [I] [164.7] SRS: sector_id=0 rnti=0x4601 crb=[5..45) re={[0, 4, 8]} "
                "symb=[13, 14) sequence_id=1 t_align=+0.0ns epre=-24.0dB rsrp=-45.0dB noise_var=-50.0dB doa=NA\n"
            )
            res = srs_suite.apply_srs_check({"state": "PASS", "reason": "", "checks": {}},
                                            self._case("srs_periodic_baseline"), d)
            self.assertEqual(res["state"], "INCOMPLETE")
            self.assertFalse(res["checks"]["SRS detection"])
            self.assertIn("median SNR", res["reason"])
            self.assertIn("|EPRE-RSRP|", res["reason"])

            # Missing SRS altogether also downgrades.
            (d / "gnb.log").write_text("")
            missing = srs_suite.apply_srs_check({"state": "PASS", "reason": "", "checks": {}},
                                                self._case("srs_periodic_baseline"), d)
            self.assertEqual(missing["state"], "INCOMPLETE")
            self.assertIn("SRS not detected", missing["reason"])


if __name__ == "__main__":
    unittest.main()
