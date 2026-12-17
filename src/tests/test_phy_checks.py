# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Run real suite verdict paths against short synthetic radio traces."""
import importlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matrix


class FeatureTests(unittest.TestCase):
    def run_case(self, name, gnb="", ue="", state="PASS"):
        channel = name.split("_")[0]
        suite = importlib.import_module(channel + "_suite")
        case = next(c for c in suite.RUNNABLE_CASES if c["name"] == name)

        def link(row, plan, out_dir, *args, **kwargs):
            (out_dir / "gnb.log").write_text(gnb)
            (out_dir / "ue.log").write_text(ue)
            return {"state": state, "checks": {"RRC setup": True},
                    "reason": "" if state == "PASS" else "original failure"}

        with tempfile.TemporaryDirectory() as tmp, patch.object(matrix, "run_cell", link):
            return getattr(suite, f"run_{channel}_case")(case, Path(tmp) / name, 1)

    def test_generic_attach_cannot_pass_a_channel_suite(self):
        for name in ("ssb_case_c_baseline", "pdcch_baseline", "pdsch_baseline",
                     "pusch_baseline", "pucch_baseline", "prach_baseline"):
            with self.subTest(name=name):
                self.assertEqual(self.run_case(name)["state"], "INCOMPLETE")
                failed = self.run_case(name, state="FAIL")
                self.assertEqual((failed["state"], failed["reason"]), ("FAIL", "original failure"))

    def test_two_step_rach_needs_both_messages(self):
        name = "prach_two_step_tdd_b4"
        gnb = ('"ssb-perRACH-OccasionAndCB-PreamblesPerSSB": {"one": "n48"}\n'
               '[PHY ] PRACH: rsi=1 detected_preambles=[{idx=62 ta=0}]\n'
               '[PHY ] PUSCH: rnti=0x10b n_rapid=62 prb=[20, 24) crc=OK\n'
               '[SCHED ] MsgB: msgb-rnti=0x470b rb=[0..9) tbs=12\n')
        ue = "RA-MsgA-PUSCH transmitted\n2-Step RA procedure succeeded."
        self.assertEqual(self.run_case(name, gnb, ue)["state"], "PASS")
        for text in ("RA-Msg3 transmitted\n4-Step RA procedure succeeded.", "RA-MsgA-PUSCH transmitted"):
            self.assertEqual(self.run_case(name, gnb, text)["state"], "INCOMPLETE")
        for token in ("MsgB:", "crc=OK", "n_rapid=", "idx=62", "prb="):
            self.assertEqual(self.run_case(name, gnb.replace(token, ""), ue)["state"], "INCOMPLETE")

    def test_cg_correlates_grant_slot_rnti_and_harq(self):
        gnb = ("[SCHED ] [189.17] UL: ue=0 rnti=0x4602 h_id=3 ss_id=0 rb=[24..30) k2=0 mcs=10\n"
               "[PHY ] [189.17] PUSCH: rnti=0x4602 harq_id=3 crc=OK\n"
               "[SCHED ] [190.1] UL: ue=0 rnti=0x4601 h_id=1 ss_id=2 rb=[0..6) k2=4\n"
               "[PHY ] [190.1] PUSCH: rnti=0x4601 harq_id=1 crc=OK\n")
        ue1 = "Configured Grant Type 1 active: period=10 offset=7 mcs=10"
        ue2 = ("Configured Grant Type 2 activated (first TX 189.17): period=10 offset=7 mcs=10\n"
               "Sent Configured Grant Confirmation MAC CE")
        self.assertEqual(self.run_case("pusch_cg_type1", gnb, ue1)["state"], "PASS")
        self.assertEqual(self.run_case("pusch_cg_type2", gnb, ue2)["state"], "PASS")
        for text in (ue1, ue2.splitlines()[0], "Configured Grant Type 2 configured"):
            self.assertEqual(self.run_case("pusch_cg_type2", gnb, text)["state"], "INCOMPLETE")
        for token in ("189.17", "0x4602", "h_id=3", "ss_id=0", "crc=OK"):
            self.assertEqual(self.run_case("pusch_cg_type2", gnb.replace(token, "wrong", 1), ue2)["state"],
                             "INCOMPLETE")

    def test_pucch_needs_decoded_formats_hopping_and_repetition(self):
        gnb = ("[PHY ] PUCCH: rnti=0x4601 format=1 prb1=0 prb2=50 ack=1\n"
               "[PHY ] PUCCH: rnti=0x4601 format=2 prb=[11, 12) prb2=39 csi1=1111\n")
        name = "pucch_f2_intraslot_hop"
        self.assertEqual(self.run_case(name, gnb)["state"], "PASS")
        for token in ("prb2=39", "format=2", "csi1=1111"):
            self.assertEqual(self.run_case(name, gnb.replace(token, "csi1=2222"))["state"], "INCOMPLETE")
        self.assertEqual(self.run_case("pucch_f1_intraslot_hop", gnb)["state"], "INCOMPLETE")
        rep = "pucch_rep2_f1_f2"
        self.assertEqual(self.run_case(rep, gnb)["state"], "INCOMPLETE")
        self.assertEqual(self.run_case(rep, gnb + "[SCHED ] PUCCH burst: rnti=0x4601 format=1 reps=2")["state"],
                         "PASS")

    def test_ss2_requires_actual_dci_and_aggregation_level(self):
        gnb = "".join(f"[PHY ] PDCCH: rnti=0x4601 ss_id=2 format={fmt} cce=0 al=4\n"
                      for fmt in ("1_1", "0_1"))
        name = "pdcch_ss2_al4_only"
        self.assertEqual(self.run_case(name, gnb)["state"], "PASS")
        for token in ("al=4", "1_1", "ss_id=2"):
            self.assertEqual(self.run_case(name, gnb.replace(token, "x", 1))["state"], "INCOMPLETE")

    def test_shared_channel_parameters_must_be_on_dedicated_grants(self):
        gnb = ("[SCHED ] [180.2] DL: ue=0 c-rnti=0x4601 h_id=0 ss_id=2 rb=[0..2) mcs=25 table=qam256\n"
               "[PHY ] [180.2] PDSCH: rnti=0x4601 h_id=0 mod=256QAM\n")
        name = "pdsch_mcs_qam256_high"
        self.assertEqual(self.run_case(name, gnb)["state"], "PASS")
        for token in ("mcs=25", "table=qam256", "ss_id=2"):
            self.assertEqual(self.run_case(name, gnb.replace(token, "x"))["state"], "INCOMPLETE")
        mismatched = gnb.replace("mcs=25", "mcs=1") + gnb.replace("180.2", "181.2").replace("qam256", "qam64")
        self.assertEqual(self.run_case(name, mismatched)["state"], "INCOMPLETE")
        gnb = ("[SCHED ] [123.1] UL: ue=0 rnti=0x4601 h_id=2 ss_id=2 rb=[2..9) tp=true table=qam64\n"
               "[PHY ] [123.1] PUSCH: rnti=0x4601 harq_id=2 crc=OK\n")
        name = "pusch_tp_n78_qam64"
        self.assertEqual(self.run_case(name, gnb)["state"], "PASS")
        self.assertEqual(self.run_case(name, gnb.replace("tp=true", "tp=false"))["state"], "INCOMPLETE")

        for token in ("123.1", "0x4601", "h_id=2", "crc=OK"):
            self.assertEqual(self.run_case(name, gnb.replace(token, "x", 1))["state"], "INCOMPLETE")

    def test_common_mcs_and_type_zero_bitmap_grant_boundaries(self):
        gnb = ("[SCHED ] [140.1] SIB1: rb=[0..6) tbs=111 mcs=9\n"
               "[SCHED ] [145.1] RAR: ra-rnti=0x10b rb=[0..1) tbs=17 mcs=9, UL: ue=0 mcs=9\n"
               "[SCHED ] [149.1] DL: ue=0 c-rnti=0x4601 h_id=0 ss_id=2 rb={[20, 24)} fdra=0, UL: ue=0 fdra=0\n"
               "[PHY ] [149.1] PDSCH: rnti=0x4601 h_id=0 mod=64QAM\n")
        for name, token in (("pdsch_mcs_fixed_sib1_rar_9", "tbs=17 mcs=9"), ("pdsch_fdra_type0_rbg1", "fdra=0")):
            self.assertEqual(self.run_case(name, gnb)["state"], "PASS")
            self.assertEqual(self.run_case(name, gnb.replace(token, "x", 1))["state"], "INCOMPLETE")

    def test_ssb_requires_decoded_beam_and_carrier(self):
        log = 'dl_arfcn:632628\nSSB arfcn:632256\n"inOneGroup": "40"'
        ue = 'Initial sync: pbch decoded sucessfully, ssb index 1\nphyCellID 0->1, arfcn_ssb 0->632256'
        self.assertEqual(self.run_case("ssb_index_1_lmax8", log, ue)["state"], "PASS")
        self.assertEqual(self.run_case("ssb_index_1_lmax8", log, ue.replace("index 1", "index 0"))["state"],
                         "INCOMPLETE")
