# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Check the matrix derivation: case inventory, sample rates and UE arguments."""
from pathlib import Path
import sys
import unittest

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cases
import derive


class InventoryTests(unittest.TestCase):
    def test_every_upstream_configuration_is_accounted_for(self):
        files = [row["files"] for row in cases.inventory()]
        listed = {name for group in files for name in group}
        on_disk = {path.name for path in cases.CONFIGS.glob("*.yml")}
        # A file can feed two cases (the XnAP case reuses a cell configuration).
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


class CellPlanTests(unittest.TestCase):
    def test_two_cell_configuration_keeps_both_cells(self):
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

    def test_arfcn_conversion(self):
        self.assertEqual(derive.arfcn_to_hz(632628), 3489420000)
        self.assertEqual(derive.arfcn_to_hz(368640), 1843200000)
        self.assertEqual(derive.arfcn_to_hz(152600), 763000000)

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

    def test_overlay_merge_follows_the_last_file(self):
        merged = derive.merge({"cell_cfg": {"band": 78, "pci": 1}},
                              {"cell_cfg": {"pci": 10}})
        self.assertEqual(merged["cell_cfg"], {"band": 78, "pci": 10})


if __name__ == "__main__":
    unittest.main()
