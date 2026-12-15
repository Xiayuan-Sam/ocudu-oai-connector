# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Check the matrix derivation: case inventory, sample rates and UE arguments."""
from pathlib import Path
import errno
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cases
import derive
import link
import matrix


class InventoryTests(unittest.TestCase):
    def test_every_upstream_configuration_is_accounted_for(self):
        files = [row["files"] for row in cases.inventory()]
        listed = {name for group in files for name in group}
        on_disk = {path.name for path in cases.CONFIGS.glob("*.yml")}
        self.assertEqual(listed, on_disk)

    def test_cell_cases_point_at_real_files(self):
        for row in cases.inventory():
            for name in row["files"]:
                self.assertTrue((cases.CONFIGS / name).is_file(), name)

    def test_skip_reason_uses_the_most_specific_prefix(self):
        self.assertIn("separate CU-CP", cases.skip_reason("cu_up_f1u_multiple_sockets"))
        self.assertIn("placement", cases.skip_reason("cu_up_multiple_cps"))

    def test_cell_cases_are_runnable_and_overlays_are_skipped(self):
        for row in cases.inventory():
            if row["kind"] != "cell":
                continue
            plan = cases.plan(row)
            self.assertNotIn("error", plan, f"{row['name']}: {plan.get('error')}")
            self.assertGreaterEqual(plan["tx_antennas"], 1)


class RateTests(unittest.TestCase):
    def test_rates_come_from_the_oai_table(self):
        self.assertEqual(derive.choose_rate(1, 51), (30.72, False))
        self.assertEqual(derive.choose_rate(1, 273), (122.88, False))
        self.assertEqual(derive.choose_rate(0, 106), (30.72, False))
        self.assertEqual(derive.choose_rate(0, 52), (15.36, False))
        self.assertIsNone(derive.choose_rate(1, 12))

    def test_three_quarter_is_preferred_when_asked_for(self):
        self.assertEqual(derive.choose_rate(1, 51, prefer_three_quarter=True), (23.04, True))
        # 184.32 MHz is supported by OAI but too heavy here, so the six-quarter rate wins.
        self.assertEqual(derive.choose_rate(1, 273, prefer_three_quarter=True), (122.88, False))

    def test_prb_table_matches_the_bandwidths_in_the_library(self):
        self.assertEqual(derive.prb_count(30, 20), 51)
        self.assertEqual(derive.prb_count(30, 100), 273)
        self.assertEqual(derive.prb_count(15, 20), 106)
        self.assertEqual(derive.prb_count(15, 10), 52)

    def test_numerology_maps_all_3gpp_scs(self):
        self.assertEqual(derive.numerology(15), 0)
        self.assertEqual(derive.numerology(30), 1)
        self.assertEqual(derive.numerology(60), 2)
        self.assertEqual(derive.numerology(120), 3)
        self.assertEqual(derive.numerology(240), 4)
        self.assertIsNone(derive.numerology(45))


class CellPlanTests(unittest.TestCase):
    def test_custom_cell_properties_overrides_base_cell(self):
        plan = cases.plan({"name": "custom", "kind": "cell",
                           "files": ["gnb_custom_cell_properties.yml"]})
        self.assertNotIn("error", plan)
        # `cells:` is the complete cell list, inheriting from `cell_cfg`.
        self.assertEqual(len(plan["cells"]), 1)
        self.assertEqual(plan["supported"][0]["prb"], 24)

    def test_runs_from_the_library_band_coverage(self):
        bands = set()
        for row in cases.inventory():
            if row["kind"] != "cell":
                continue
            plan = cases.plan(row)
            bands.update(cell["band"] for cell in plan["supported"])
        self.assertGreaterEqual(bands, {3, 28, 78})


class StartupOutputTests(unittest.TestCase):
    SUMMARY = ("Cell pci=1, bw=20 MHz, 1T1R, dl_arfcn=632628 (n78), dl_freq=3489.42 MHz, "
               "dl_ssb_arfcn=632256, ul_freq=3489.42 MHz\n")
    DERIVED = ("2026-01-01T00:00:00 [GNB] [I] SSB derived parameters for cell: 1, band: 78, "
               "dl_arfcn:632628, nof_crbs: 51 scs:30kHz, ssb_scs:30kHz:\n"
               "\t - SSB offset pointA:0 \n\t - k_SSB:0 \n\t - SSB arfcn:632256 \n")

    def test_summary_and_derivation_are_merged(self):
        cells = derive.parse_cells(self.SUMMARY, self.DERIVED)
        self.assertEqual(len(cells), 1)
        self.assertEqual(cells[0]["prb"], 51)
        self.assertEqual(cells[0]["scs_khz"], 30)
        self.assertEqual(cells[0]["dl_freq_hz"], 3489420000)

    def test_fdd_cell_ssb_offset_is_derived(self):
        summary = ("Cell pci=1, bw=20 MHz, 1T1R, dl_arfcn=368640 (n3), dl_freq=1843.2 MHz, "
                   "dl_ssb_arfcn=367230, ul_freq=1748.2 MHz\n")
        derived = ("[GNB] SSB derived parameters for cell: 1, band: 3, dl_arfcn:368640, "
                   "nof_crbs: 106 scs:15kHz, ssb_scs:15kHz:\n"
                   "\t - SSB offset pointA:3 \n\t - k_SSB:10 \n")
        cell = derive.parse_cells(summary, derived)[0]
        args = derive.ue_args(cell)
        self.assertEqual(args["ssb"], 46)          # 12 * 3 + 10
        self.assertEqual(args["numerology"], 0)
        self.assertEqual(args["prb"], 106)
        self.assertEqual(args["dl_freq_hz"], 1843200000)
        self.assertEqual(args["ul_offset_hz"], -95000000)

    def test_tdd_cell_ul_offset_is_zero(self):
        cell = derive.parse_cells(self.SUMMARY, self.DERIVED)[0]
        self.assertEqual(derive.ue_args(cell)["ul_offset_hz"], 0)

    def test_arfcn_conversion(self):
        self.assertEqual(derive.arfcn_to_hz(632628), 3489420000)
        self.assertEqual(derive.arfcn_to_hz(368640), 1843200000)
        self.assertEqual(derive.arfcn_to_hz(152600), 763000000)
        self.assertEqual(derive.arfcn_to_hz(2054167), 26500080000)

    def test_fr2_cell_ssb_offset_uses_60khz_rb_and_common_scs_kssb(self):
        summary = ("Cell pci=1, bw=100 MHz, 1T1R, dl_arfcn=2070833 (n257), "
                   "dl_freq=27500.04 MHz, dl_ssb_arfcn=2070523, ul_freq=27500.04 MHz\n")
        derived = ("SSB derived parameters for cell: 1, band: 257, dl_arfcn:2070833, "
                   "nof_crbs: 66 scs:120kHz, ssb_scs:120kHz:\n"
                   "\t - SSB offset pointA:20\n\t - k_SSB:1\n")
        cell = derive.parse_cells(summary, derived)[0]
        args = derive.ue_args(cell)
        self.assertEqual(args["numerology"], 3)
        self.assertEqual(args["prb"], 66)
        self.assertEqual(args["ssb"], 121)
        self.assertEqual(args["ul_offset_hz"], 0)

    def test_split_deployment_falls_back_to_the_configuration(self):
        cell = derive.parse_cells(self.SUMMARY, "")
        target = {"common_scs": 30, "prb": 51}
        completed = derive.complete(cell[0], target)
        self.assertEqual(derive.ue_args(completed)["prb"], 51)


class GeneratedConfigTests(unittest.TestCase):
    def test_hardware_radio_is_replaced(self):
        source = yaml.safe_load((cases.CONFIGS / "gnb_rf_n310_fdd_n3_20mhz.yml").read_text())
        config = derive.runnable_config(source, 30.72, [2000], [2001], Path("/tmp/case"))
        self.assertNotIn("ru_ofh", config)
        self.assertEqual(config["ru_sdr"]["device_driver"], "zmq")
        self.assertNotIn("clock", config["ru_sdr"])       # the UHD keys are gone
        self.assertTrue(config["cu_cp"]["amf"]["no_core"])
        self.assertEqual(config["log"]["filename"], "/tmp/case/gnb.log")

    def test_one_port_per_antenna(self):
        radio = derive.zmq_radio(61.44, [2000, 2001], [2002])
        self.assertIn("tx_port0=tcp://127.0.0.1:2000", radio["device_args"])
        self.assertIn("tx_port1=tcp://127.0.0.1:2001", radio["device_args"])
        self.assertIn("rx_port0=tcp://127.0.0.1:2002", radio["device_args"])

    def test_zmq_tx_gain_backoff_scales_with_positive_pdsch_boost(self):
        base = {"cell_cfg": {"band": 78, "csi": {"pwr_ctrl_offset": -8}}}
        cfg_neg = derive.runnable_config(base, 30.72, [2000], [2001], Path("/tmp/case"))
        self.assertNotIn("amplitude_control", cfg_neg["ru_sdr"])
        boost = {"cell_cfg": {"band": 78, "csi": {"pwr_ctrl_offset": 15, "pwr_ctrl_offset_ss": 0}}}
        cfg_pos = derive.runnable_config(boost, 30.72, [2000], [2001], Path("/tmp/case"))
        self.assertEqual(cfg_pos["ru_sdr"]["amplitude_control"]["tx_gain_backoff"], 27.0)

    def test_overlay_merge_follows_the_last_file(self):
        merged = derive.merge({"cell_cfg": {"band": 78, "pci": 1}},
                              {"cell_cfg": {"pci": 10}})
        self.assertEqual(merged["cell_cfg"], {"band": 78, "pci": 10})

    def test_core_overlay_enables_amf_and_preserves_split_f1(self):
        overlay = yaml.safe_load((Path(__file__).resolve().parents[1] / "configs/gnb_zmq_with_core.yml").read_text())
        source = yaml.safe_load((cases.CONFIGS / "gnb_rf_n310_fdd_n3_20mhz.yml").read_text())
        cfg = derive.runnable_config(source, 30.72, [2000], [2001], Path("/tmp/case"),
                                     no_core=False, core_overlay=overlay)
        self.assertFalse(cfg["cu_cp"]["amf"]["no_core"])
        self.assertEqual(cfg["cu_cp"]["amf"]["addrs"], "10.53.1.2")
        self.assertEqual(cfg["cu_up"]["ngu"]["socket"][0]["bind_addr"], "10.53.1.1")

        cu = yaml.safe_load((cases.CONFIGS / "cu.yml").read_text())
        cu_core = derive.apply_core_overlay(cu, overlay)
        self.assertEqual(cu_core["cu_cp"]["f1ap"]["bind_addrs"], "127.0.10.1")
        self.assertEqual(cu_core["cu_up"]["f1u"]["socket"][0]["bind_addr"], "127.0.10.1")
        self.assertEqual(cu_core["cu_up"]["ngu"]["socket"][0]["bind_addr"], "10.53.1.1")
        self.assertFalse(cu_core["cu_cp"]["amf"]["no_core"])


class MatrixRuntimeTests(unittest.TestCase):
    ROW = {"name": "cu_du_split", "files": ["cu.yml", "du.yml"], "kind": "split", "note": "split"}
    SPEC = {"band": 78, "bandwidth_mhz": 20, "scs_khz": 30, "prb": 51, "srate": 30.72, "antennas": "1T1R"}
    DERIVED = {"numerology": 1, "prb": 51, "band": 78, "dl_freq_hz": 3750000000, "ssb": 2, "ue_tx": 1, "ue_rx": 1}

    def test_split_verdict_reads_du_and_cu_stdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "du.stdout").write_text("Cell pci=1, bw=20 MHz, 1T1R\n")
            (out / "du.log").write_text("SSB derived parameters\nPRACH: idx=1\nPUSCH: crc=OK\n")
            (out / "cu.log").write_text('"RRC Setup Procedure" finished successfully\n')
            (out / "ue.log").write_text("UE synchronized\nRAR-Msg2 decoded\nNR_RRC_CONNECTED\n")
            res = matrix.verdict(self.ROW, out, True, [0, 0, 0], self.DERIVED, {}, self.SPEC)
            self.assertEqual(res["state"], "PASS")
            self.assertTrue(res["milestones"]["cell up"])

    def test_split_verdict_detects_cu_fatal_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "cu.stdout").write_text("OCUDU ERROR: F1 bind failed\nAddress already in use\n")
            res = matrix.verdict(self.ROW, out, False, [1], None, None, self.SPEC)
            self.assertEqual(res["state"], "FAIL")
            self.assertIn("F1 bind failed", res["reason"])

    def test_verdict_fails_when_cell_params_not_parsed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "gnb.stdout").write_text("Cell pci=1\n")
            res = matrix.verdict(self.ROW, out, True, [0], None, None, self.SPEC)
            self.assertEqual(res["state"], "FAIL")
            self.assertIn("could not parse", res["reason"])

    def test_ue_command_respects_three_quarter_and_mimo(self):
        ports = {"ue_tx": [3001, 3002], "gnb_tx": [4001, 4002]}
        args = {**self.DERIVED, "ue_tx": 2, "ue_rx": 2, "ul_offset_hz": -55000000}
        cmd_full = matrix.ue_command(args, False, ports)
        self.assertNotIn("-E", cmd_full)
        self.assertIn("--ue-nb-ant-tx", cmd_full)
        self.assertIn("uecap_ports2.xml", " ".join(cmd_full))
        self.assertIn("--CO", cmd_full)
        self.assertEqual(cmd_full[cmd_full.index("--CO") + 1], "-55000000")
        cmd_tq = matrix.ue_command({**self.DERIVED, "ul_offset_hz": 0}, True,
                                   {"ue_tx": [3001], "gnb_tx": [4001]})
        self.assertIn("-E", cmd_tq)
        self.assertNotIn("--ue-nb-ant-tx", cmd_tq)
        self.assertNotIn("--CO", cmd_tq)

    def test_report_includes_case_names_and_does_not_truncate_stdout(self):
        verdicts = [
            {"case": "c1", "files": ["a.yml"], "state": "PASS", "reason": "", "note": "n1", "run": self.SPEC},
            {"case": "c2", "files": ["b.yml"], "state": "SKIP", "reason": "r2", "note": "r2"},
            {"case": "c3", "files": ["c.yml"], "state": "FAIL", "reason": "r3", "note": "n3"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            stdout_lines = matrix.report(verdicts, out)
            self.assertEqual(len(stdout_lines), 5)  # 3 verdicts + blank + Totals
            self.assertIn("PASS c1: n1", stdout_lines[0])
            self.assertIn("SKIP c2: r2", stdout_lines[1])
            self.assertIn("FAIL c3: r3", stdout_lines[2])
            self.assertIn("FAIL 1, PASS 1, SKIP 1", stdout_lines[4])
            md = (out / "matrix.md").read_text()
            self.assertIn("FAIL c3: r3", md)

    def test_wait_for_checks_extra_log_files(self):
        class FakeProc:
            def __init__(self, log):
                self.log = log

            def alive(self):
                return True

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            stdout = out / "gnb.stdout"
            logfile = out / "gnb.log"
            stdout.write_text("Cell pci=1\n")
            logfile.write_text("SSB derived parameters for cell: 1\n")
            self.assertFalse(matrix.wait_for([FakeProc(stdout)], "SSB derived parameters", timeout=0.05))
            self.assertTrue(matrix.wait_for([FakeProc(stdout)], "SSB derived parameters",
                                            timeout=0.05, files=[logfile]))

    def test_core_verdict_requires_pdu_session_and_bidirectional_payload(self):
        row = {"name": "n3_20mhz_fdd_n310", "files": ["gnb_rf_n310_fdd_n3_20mhz.yml"],
               "kind": "cell", "note": "n3 FDD"}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "gnb.stdout").write_text("Cell pci=1, bw=20 MHz, 1T1R\n")
            (out / "gnb.log").write_text(
                "SSB derived parameters\nPRACH: idx=1\nPUSCH: crc=OK\n"
                '"NG Setup Procedure" finished successfully\n'
                '"RRC Setup Procedure" finished successfully\n'
                '"PDU Session Resource Setup Procedure" finished successfully\n'
            )
            (out / "ue.log").write_text(
                "UE synchronized\nRAR-Msg2 decoded\nNR_RRC_CONNECTED\n"
                "Received Registration Accept\n"
                "PDU Session Establishment Accept\n"
                "[OIP] TUN Interface oaitun_ue1 successfully configured, IPv4 10.45.1.2, IPv6 (null)\n"
            )
            good_payload = {
                "ping": {"ok": True, "transmitted": 3, "received": 3, "rtt_ms": {"avg": 14.5}},
                "throughput": {"ok": True, "tool": "iperf3", "ul_bytes": 500000, "ul_mbps": 1.33,
                               "dl_bytes": 1000000, "dl_mbps": 2.67},
                "ok": True,
            }
            res_pass = matrix.verdict(row, out, True, [0, 0], self.DERIVED, {}, self.SPEC,
                                      core=True, payload_res=good_payload)
            self.assertEqual(res_pass["state"], "PASS")
            self.assertTrue(res_pass["checks"]["PDU session (gNB)"])
            self.assertTrue(res_pass["checks"]["UL payload"])
            self.assertTrue(res_pass["checks"]["DL payload"])

            bad_dl = {
                "ping": {"ok": True, "transmitted": 3, "received": 3, "rtt_ms": {"avg": 14.5}},
                "throughput": {"ok": False, "tool": "iperf3", "ul_bytes": 500000, "ul_mbps": 1.33,
                               "dl_bytes": 0, "dl_mbps": 0.0, "error": "timeout"},
                "ok": False,
            }
            res_inc = matrix.verdict(row, out, True, [0, 0], self.DERIVED, {}, self.SPEC,
                                     core=True, payload_res=bad_dl)
            self.assertEqual(res_inc["state"], "INCOMPLETE")
            self.assertIn("DL payload", res_inc["reason"])

            stdout_lines = matrix.report([res_pass], out)
            self.assertIn("ping 3/3 14.5ms, iperf3 UL 1.33 / DL 2.67 Mbps", stdout_lines[0])

            # Non-zero HARQ failures must downgrade PASS to INCOMPLETE.
            (out / "gnb.log").write_text(
                (out / "gnb.log").read_text()
                + "2026-12-13 [PHY     ] [I] [548.5] PUSCH: rnti=0x4601 tbs=9222 crc=KO sinr=-22dB\n"
            )
            res_harq = matrix.verdict(row, out, True, [0, 0], self.DERIVED, {}, self.SPEC,
                                      core=True, payload_res=good_payload)
            self.assertEqual(res_harq["state"], "INCOMPLETE")
            self.assertFalse(res_harq["checks"]["0 HARQ failures"])
            self.assertIn("HARQ failures detected", res_harq["reason"])

    def test_min_k1_k2_derives_ue_rx2tx_capability(self):
        base = derive.parse_cells(StartupOutputTests.SUMMARY, "")[0]
        target = {"common_scs": 15, "prb": 52, "pusch": {"min_k2": 2}}
        args = derive.ue_args(derive.complete(dict(base), target))
        self.assertEqual(args["rx2tx"], 2)
        cmd = matrix.ue_command(args, False, {"ue_tx": [41000], "gnb_tx": [41001]})
        self.assertEqual(cmd[cmd.index("--ue-capability-rx2tx") + 1], "2")

        # min_k1 / min_k2 = 1 derives rx2tx = 1 (supported via oai/0014); >=3 keeps default 3.
        target["pusch"]["min_k2"] = 1
        self.assertEqual(derive.ue_args(derive.complete(dict(base), target))["rx2tx"], 1)
        target_k1 = {"common_scs": 30, "prb": 51, "pucch": {"min_k1": 2}}
        self.assertEqual(derive.ue_args(derive.complete(dict(base), target_k1))["rx2tx"], 2)
        target_both = {"common_scs": 15, "prb": 52, "pucch": {"min_k1": 1}, "pusch": {"min_k2": 2}}
        self.assertEqual(derive.ue_args(derive.complete(dict(base), target_both))["rx2tx"], 1)
        target["pusch"]["min_k2"] = 4
        args_default = derive.ue_args(derive.complete(dict(base), target))
        self.assertNotIn("rx2tx", args_default)
        cmd_default = matrix.ue_command(args_default, False, {"ue_tx": [41000], "gnb_tx": [41001]})
        self.assertEqual(cmd_default[cmd_default.index("--ue-capability-rx2tx") + 1], "3")


class LinkTests(unittest.TestCase):
    def test_healthy_requires_running_before_stop_and_clean_exit(self):
        self.assertTrue(link.healthy({"before_stop": [None, None], "exits": [0, 0], "forced": []}))
        self.assertFalse(link.healthy({"before_stop": [None, 1], "exits": [0, 1], "forced": []}))
        self.assertFalse(link.healthy({"before_stop": [None, None], "exits": [0, 0], "forced": [123]}))

    def test_prepare_configs_rewrites_ports_and_paths_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            files = link.prepare_configs(folder, 41000, 41001, core=True)
            self.assertEqual(files, ["gnb.yml", "core.yml"])
            gnb = yaml.safe_load((folder / "gnb.yml").read_text())
            core = yaml.safe_load((folder / "core.yml").read_text())
            self.assertEqual(gnb["ru_sdr"]["device_args"],
                             "tx_port=tcp://127.0.0.1:41000,rx_port=tcp://127.0.0.1:41001")
            self.assertEqual(gnb["log"]["filename"], str(folder / "gnb.log"))
            self.assertEqual(gnb["pcap"]["mac_filename"], str(folder / "gnb_mac.pcap"))
            self.assertEqual(core["pcap"]["ngap_filename"], str(folder / "gnb_ngap.pcap"))

    def test_core_status_distinguishes_missing_sctp_support(self):
        with patch("socket.socket", side_effect=OSError(errno.EPROTONOSUPPORT, "Protocol not supported")):
            ready, msg = link.core_status()
            self.assertFalse(ready)
            self.assertIn("SCTP", msg)


if __name__ == "__main__":
    unittest.main()
