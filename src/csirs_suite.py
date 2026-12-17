#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP CSI-RS conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP CSI-RS & CSI reporting dimension supported by the pinned OCUDU
snapshot (baseline 1-port NZP/ZP/TRS/CSI-IM, CSI-RS disabled, periodicities
10/20/40/80 ms across TDD 30 kHz & FDD 15 kHz, periodic PUCCH vs aperiodic
PUSCH CSI reporting, 1/2/4-port NZP-CSI-RS & fd-CDM2, Type-I single-panel &
Type-II codebooks, RI restriction, CQI Tables 1/2/3, TRS symbol shift {6,10}
with ZP symbol 9, custom NZP/ZP/TRS slot offsets, powerControlOffset -8..15 dB,
and PCI-driven RE comb & scrambling shifts), and records 3GPP CSI-RS features
that OCUDU cannot run.
"""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import sys
import time

import derive
import link
import matrix
import payload

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "results/csirs"

_BASE_N78 = {
    "dl_arfcn": 632628,
    "band": 78,
    "channel_bandwidth_MHz": 20,
    "common_scs": 30,
    "plmn": "00101",
    "tac": 7,
    "pci": 1,
}

_BASE_N3 = {
    "dl_arfcn": 365000,
    "band": 3,
    "channel_bandwidth_MHz": 20,
    "common_scs": 15,
    "plmn": "00101",
    "tac": 7,
    "pci": 1,
}

_BASE_N3_10M = {**_BASE_N3, "channel_bandwidth_MHz": 10}
_MIMO_2x2 = {"nof_antennas_dl": 2, "nof_antennas_ul": 2}
_MIMO_4x4 = {"nof_antennas_dl": 4, "nof_antennas_ul": 4}


def _cell(base, *overrides):
    return derive.merge(base, *overrides)


# --- Runnable CSI-RS conformance cases ---------------------------------------

RUNNABLE_CASES = [
    # Baseline & Disabled
    {
        "name": "csirs_baseline",
        "dimension": "baseline",
        "spec_ref": "TS 38.211 Table 7.4.1.5.3-1 (1-port no_CDM NZP, ZP row 4 sym 8, TRS {4,8}, periodic PUCCH 20 ms)",
        "description": "Baseline n78 20 MHz 30 kHz TDD: 1-port NZP-CSI-RS, ZP-CSI-RS, TRS, CSI-IM, periodic CSI 20 ms",
        "cell_cfg": _cell(_BASE_N78),
    },
    {
        "name": "csirs_disabled",
        "dimension": "baseline",
        "spec_ref": "TS 38.331 CSI-MeasConfig omitted (csi_rs_enabled=false)",
        "description": "CSI-RS and CSI reporting completely disabled (csi_rs_enabled=false, nof_cell_csi_res=0)",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"csi_rs_enabled": False}, "pucch": {"nof_cell_csi_res": 0}}),
    },
    # CSI-RS Periodicity (TS 38.214 §5.1.6.1.1 & TS 38.331)
    {
        "name": "csirs_period_10ms_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.214 §5.1.6.1.1 (csi_rs_period=10 ms / 20 slots at 30 kHz, 51 PRBs <= 52)",
        "description": "n78 30 kHz TDD fast CSI-RS & CSI report periodicity 10 ms (20 slots)",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"csi_rs_period": 10}}),
    },
    {
        "name": "csirs_period_40ms_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 CSI-ResourcePeriodicityAndOffset (slots80 / 40 ms at 30 kHz)",
        "description": "n78 30 kHz TDD CSI-RS & CSI report periodicity 40 ms (80 slots)",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"csi_rs_period": 40}}),
    },
    {
        "name": "csirs_period_80ms_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 CSI-ResourcePeriodicityAndOffset (slots160 / 80 ms at 30 kHz)",
        "description": "n78 30 kHz TDD CSI-RS & CSI report periodicity 80 ms (160 slots)",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"csi_rs_period": 80}}),
    },
    {
        "name": "csirs_period_10ms_fdd_10mhz",
        "dimension": "periodicity",
        "spec_ref": "TS 38.214 §5.1.6.1.1 (10 ms / 10 slots at 15 kHz FDD, 52 PRBs boundary)",
        "description": "n3 10 MHz 15 kHz FDD (52 PRBs) fast CSI-RS periodicity 10 ms (meas=2, trs=5)",
        "cell_cfg": _cell(_BASE_N3_10M, {
            "csi": {"csi_rs_period": 10, "meas_csi_rs_slot_offset": 2, "tracking_csi_rs_slot_offset": 5},
        }),
    },
    {
        "name": "csirs_period_20ms_fdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 CSI-ResourcePeriodicityAndOffset (slots20 / 20 ms at 15 kHz FDD)",
        "description": "n3 20 MHz 15 kHz FDD CSI-RS periodicity 20 ms (20 slots)",
        "cell_cfg": _cell(_BASE_N3, {"csi": {"csi_rs_period": 20}}),
    },
    {
        "name": "csirs_period_80ms_fdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 CSI-ResourcePeriodicityAndOffset (slots80 / 80 ms at 15 kHz FDD)",
        "description": "n3 20 MHz 15 kHz FDD CSI-RS periodicity 80 ms (80 slots)",
        "cell_cfg": _cell(_BASE_N3, {"csi": {"csi_rs_period": 80}}),
    },
    {
        "name": "csirs_period_10ms_2port_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.214 §5.1.6.1.1 (2-port fd_CDM2 CSI-RS at 10 ms / 20 slots)",
        "description": "n78 2T2R 30 kHz TDD 2-port CSI-RS with fast 10 ms periodicity",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {"csi": {"csi_rs_period": 10}}),
    },
    # Aperiodic CSI Reporting on PUSCH (TS 38.214 §5.2.1.4 & DCI 0_1 CSI Request)
    {
        "name": "csirs_aperiodic_1port_tdd",
        "dimension": "aperiodic_report",
        "spec_ref": "TS 38.214 §5.2.1.4 (aperiodic CSI-ReportConfig triggered via DCI 0_1 on PUSCH, 1-port TDD)",
        "description": "n78 30 kHz TDD aperiodic CSI reporting on PUSCH (report_type=aperiodic, 1 port)",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"report_type": "aperiodic"}, "pucch": {"nof_cell_csi_res": 0}}),
    },
    {
        "name": "csirs_aperiodic_1port_fdd",
        "dimension": "aperiodic_report",
        "spec_ref": "TS 38.214 §5.2.1.4 (aperiodic CSI reporting on PUSCH, 1-port FDD)",
        "description": "n3 15 kHz FDD aperiodic CSI reporting on PUSCH (report_type=aperiodic, 1 port)",
        "cell_cfg": _cell(_BASE_N3, {"csi": {"report_type": "aperiodic"}, "pucch": {"nof_cell_csi_res": 0}}),
    },
    {
        "name": "csirs_aperiodic_2port_mimo",
        "dimension": "aperiodic_report",
        "spec_ref": "TS 38.214 §5.2.1.4 (aperiodic 2-port Type-I RI/PMI/CQI on PUSCH)",
        "description": "n78 2T2R TDD aperiodic CSI reporting on PUSCH (2-port Type-I codebook)",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {
            "csi": {"report_type": "aperiodic"}, "pucch": {"nof_cell_csi_res": 0},
        }),
    },
    {
        "name": "csirs_aperiodic_4port_mimo",
        "dimension": "aperiodic_report",
        "spec_ref": "TS 38.214 §5.2.1.4 (aperiodic 4-port Type-I RI/PMI/CQI on PUSCH)",
        "description": "n78 4T4R TDD aperiodic CSI reporting on PUSCH (4-port Type-I codebook)",
        "cell_cfg": _cell(_BASE_N78, _MIMO_4x4, {
            "csi": {"report_type": "aperiodic"}, "pucch": {"nof_cell_csi_res": 0},
        }),
    },
    {
        "name": "csirs_aperiodic_cqi_table2",
        "dimension": "aperiodic_report",
        "spec_ref": "TS 38.214 §5.2.1.4 / Table 5.2.2.1-3 (aperiodic CSI with 256QAM CQI Table 2)",
        "description": "n78 30 kHz TDD aperiodic CSI reporting on PUSCH with 256QAM CQI Table 2",
        "cell_cfg": _cell(_BASE_N78, {
            "pdsch": {"mcs_table": "qam256"},
            "csi": {"report_type": "aperiodic"},
            "pucch": {"nof_cell_csi_res": 0},
        }),
    },
    # Antenna Ports, CDM & Codebooks (TS 38.211 Table 7.4.1.5.3-1 & TS 38.214 §5.2.2.2)
    {
        "name": "csirs_2port_type1_tdd",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.211 Table 7.4.1.5.3-1 row 3 / TS 38.214 §5.2.2.2.1 (2-port fd-CDM2 Type-I TDD)",
        "description": "n78 2T2R TDD: 2-port NZP-CSI-RS (fd-CDM2) + Type-I single-panel codebook + periodic RI/PMI/CQI",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2),
    },
    {
        "name": "csirs_2port_type1_fdd",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.211 Table 7.4.1.5.3-1 row 3 / TS 38.214 §5.2.2.2.1 (2-port fd-CDM2 Type-I FDD)",
        "description": "n3 2T2R 15 kHz FDD: 2-port NZP-CSI-RS (fd-CDM2) + Type-I single-panel codebook",
        "cell_cfg": _cell(_BASE_N3, _MIMO_2x2),
    },
    {
        "name": "csirs_4port_type1_tdd",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.211 Table 7.4.1.5.3-1 row 4 / TS 38.214 §5.2.2.2.1 (4-port fd-CDM2 Type-I N1=2,N2=1 TDD)",
        "description": "n78 4T4R TDD: 4-port NZP-CSI-RS (fd-CDM2) + Type-I single-panel (2,1) codebook + periodic RI/PMI/CQI",
        "cell_cfg": _cell(_BASE_N78, _MIMO_4x4),
    },
    {
        "name": "csirs_4port_type1_fdd",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.211 Table 7.4.1.5.3-1 row 4 / TS 38.214 §5.2.2.2.1 (4-port fd-CDM2 Type-I N1=2,N2=1 FDD)",
        "description": "n3 4T4R 15 kHz FDD: 4-port NZP-CSI-RS (fd-CDM2) + Type-I single-panel (2,1) codebook",
        "cell_cfg": _cell(_BASE_N3, _MIMO_4x4),
    },
    {
        "name": "csirs_4port_type2_codebook",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.214 §5.2.2.2.3 (4-port Type-II codebook enabled with aperiodic CSI on PUSCH)",
        "description": "n78 4T4R TDD with type2_codebook_enabled=true and aperiodic CSI reporting on PUSCH",
        "cell_cfg": _cell(_BASE_N78, _MIMO_4x4, {
            "csi": {"report_type": "aperiodic", "type2_codebook_enabled": True},
            "pucch": {"nof_cell_csi_res": 0},
        }),
    },
    {
        "name": "csirs_4port_max_rank_2",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.214 §5.2.2.2.1 (4-port Type-I codebook with RI restriction bitmap = rank <= 2)",
        "description": "n78 4T4R TDD with 4-port CSI-RS and Type-I RI restriction capped at max_rank=2",
        "cell_cfg": _cell(_BASE_N78, _MIMO_4x4, {"pdsch": {"max_rank": 2}}),
    },
    # CQI Tables (TS 38.214 Tables 5.2.2.1-2 / 3 / 4)
    {
        "name": "csirs_cqi_table2_qam256",
        "dimension": "cqi_table",
        "spec_ref": "TS 38.214 Table 5.2.2.1-3 (CSI-ReportConfig cqi-Table = table2 for 256QAM)",
        "description": "CSI-ReportConfig with CQI Table 2 (256QAM, pdsch.mcs_table=qam256)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"mcs_table": "qam256"}}),
    },
    {
        "name": "csirs_cqi_table3_qam64lowse",
        "dimension": "cqi_table",
        "spec_ref": "TS 38.214 Table 5.2.2.1-4 (CSI-ReportConfig cqi-Table = table3 for qam64LowSE)",
        "description": "CSI-ReportConfig with CQI Table 3 (URLLC low-SE, pdsch.mcs_table=qam64lowse)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"mcs_table": "qam64lowse"}}),
    },
    {
        "name": "csirs_cqi_table2_2port_mimo",
        "dimension": "cqi_table",
        "spec_ref": "TS 38.214 Table 5.2.2.1-3 (2-port Type-I RI/PMI + CQI Table 2 256QAM)",
        "description": "n78 2T2R TDD with 2-port Type-I CSI and CQI Table 2 (256QAM)",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {"pdsch": {"mcs_table": "qam256"}}),
    },
    # Time-Domain Symbols & Slot Offsets (NZP / ZP / TRS)
    {
        "name": "csirs_trs_syms_6_10_zp_sym9",
        "dimension": "time_domain",
        "spec_ref": "TS 38.214 §5.1.6.1.1 (TRS symbols {6,10} and ZP-CSI-RS symbol 9 with PDSCH DMRS pos3)",
        "description": "PDSCH dmrs_additional_position=3 shifting TRS to symbols {6,10} and ZP-CSI-RS to symbol 9",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"dmrs_additional_position": 3}}),
    },
    {
        "name": "csirs_meas_offset_5_tdd",
        "dimension": "time_domain",
        "spec_ref": "TS 38.331 NZP-CSI-RS-Resource (custom meas_csi_rs_slot_offset=5 on 30 kHz TDD)",
        "description": "Custom measurement NZP-CSI-RS slot offset = 5 on n78 30 kHz TDD",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"meas_csi_rs_slot_offset": 5}}),
    },
    {
        "name": "csirs_meas_offset_12_tdd",
        "dimension": "time_domain",
        "spec_ref": "TS 38.331 NZP-CSI-RS-Resource (custom meas_csi_rs_slot_offset=12 on 30 kHz TDD)",
        "description": "Custom measurement NZP-CSI-RS slot offset = 12 (second TDD period) on n78 TDD",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"meas_csi_rs_slot_offset": 12}}),
    },
    {
        "name": "csirs_tracking_offset_12_tdd",
        "dimension": "time_domain",
        "spec_ref": "TS 38.214 §5.1.6.1.1 (custom TRS tracking_csi_rs_slot_offset=12 on 30 kHz TDD)",
        "description": "Custom 2-slot TRS burst starting at tracking_csi_rs_slot_offset=12 on n78 TDD",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"tracking_csi_rs_slot_offset": 12}}),
    },
    {
        "name": "csirs_zp_offset_5_tdd",
        "dimension": "time_domain",
        "spec_ref": "TS 38.331 ZP-CSI-RS-Resource (zp_csi_rs_slot_offset=5 distinct from meas offset 2, TDD)",
        "description": "Distinct ZP-CSI-RS slot offset (5) decoupled from NZP measurement offset (2) on TDD",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"meas_csi_rs_slot_offset": 2, "zp_csi_rs_slot_offset": 5}}),
    },
    {
        "name": "csirs_meas_offset_5_fdd",
        "dimension": "time_domain",
        "spec_ref": "TS 38.331 NZP-CSI-RS-Resource (custom meas_csi_rs_slot_offset=5 on 15 kHz FDD)",
        "description": "Custom measurement NZP-CSI-RS slot offset = 5 on n3 15 kHz FDD",
        "cell_cfg": _cell(_BASE_N3, {"csi": {"meas_csi_rs_slot_offset": 5}}),
    },
    {
        "name": "csirs_tracking_offset_15_fdd",
        "dimension": "time_domain",
        "spec_ref": "TS 38.214 §5.1.6.1.1 (custom TRS tracking_csi_rs_slot_offset=15 on 15 kHz FDD)",
        "description": "Custom 2-slot TRS burst at tracking_csi_rs_slot_offset=15 on n3 15 kHz FDD",
        "cell_cfg": _cell(_BASE_N3, {"csi": {"tracking_csi_rs_slot_offset": 15}}),
    },
    {
        "name": "csirs_zp_offset_4_fdd",
        "dimension": "time_domain",
        "spec_ref": "TS 38.331 ZP-CSI-RS-Resource (zp_csi_rs_slot_offset=4 distinct from meas offset 2, FDD)",
        "description": "Distinct ZP-CSI-RS slot offset (4) decoupled from NZP measurement offset (2) on FDD",
        "cell_cfg": _cell(_BASE_N3, {"csi": {"meas_csi_rs_slot_offset": 2, "zp_csi_rs_slot_offset": 4}}),
    },
    # Power Control Offset (TS 38.214 §5.2.2.3.1 powerControlOffset -8..15 dB)
    {
        "name": "csirs_pwr_offset_neg8",
        "dimension": "power_offset",
        "spec_ref": "TS 38.214 §5.2.2.3.1 (NZP-CSI-RS powerControlOffset = -8 dB minimum)",
        "description": "NZP-CSI-RS powerControlOffset = -8 dB (PDSCH-to-CSI-RS EPRE ratio minimum)",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"pwr_ctrl_offset": -8}}),
    },
    {
        "name": "csirs_pwr_offset_6",
        "dimension": "power_offset",
        "spec_ref": "TS 38.214 §5.2.2.3.1 (NZP-CSI-RS powerControlOffset = +6 dB)",
        "description": "NZP-CSI-RS powerControlOffset = +6 dB",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"pwr_ctrl_offset": 6}}),
    },
    {
        "name": "csirs_pwr_offset_15",
        "dimension": "power_offset",
        "spec_ref": "TS 38.214 §5.2.2.3.1 (NZP-CSI-RS powerControlOffset = +15 dB maximum)",
        "description": "NZP-CSI-RS powerControlOffset = +15 dB (PDSCH-to-CSI-RS EPRE ratio maximum)",
        "cell_cfg": _cell(_BASE_N78, {"csi": {"pwr_ctrl_offset": 15}}),
    },
    # PCI-Driven Frequency Comb & Scrambling Shifts (TS 38.211 §7.4.1.5.2-3)
    {
        "name": "csirs_pci_5_comb_shift",
        "dimension": "freq_comb_and_scram",
        "spec_ref": "TS 38.211 §7.4.1.5.3 (PCI=5 -> 1-port k0=5, ZP group 2, scramblingID=5)",
        "description": "PCI=5 shifting 1-port NZP-CSI-RS frequency RE comb to k0=5, ZP group 2, and scrambling ID 5",
        "cell_cfg": _cell(_BASE_N78, {"pci": 5}),
    },
    {
        "name": "csirs_pci_11_comb_shift",
        "dimension": "freq_comb_and_scram",
        "spec_ref": "TS 38.211 §7.4.1.5.3 (PCI=11 -> 1-port max k0=11, ZP group 2, scramblingID=11)",
        "description": "PCI=11 shifting 1-port NZP-CSI-RS frequency RE comb to max k0=11 and scrambling ID 11",
        "cell_cfg": _cell(_BASE_N78, {"pci": 11}),
    },
    {
        "name": "csirs_2port_pci_5",
        "dimension": "freq_comb_and_scram",
        "spec_ref": "TS 38.211 §7.4.1.5.3 (2-port fd-CDM2 with PCI=5 -> comb shift k0=5, scramblingID=5)",
        "description": "2T2R PCI=5 shifting 2-port fd-CDM2 NZP-CSI-RS comb to highest RE pair and scrambling ID 5",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {"pci": 5}),
    },
]


# --- 3GPP CSI-RS cases OCUDU itself cannot run -------------------------------

OCUDU_UNSUPPORTED = [
    {
        "name": "csirs_ports_12_16_24_32",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.211 Table 7.4.1.5.3-1 rows 9..18 (12, 16, 24, 32-port CSI-RS)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:292,316,693",
        "reason": "OCUDU csi_helper rejects nof_ports > 8; 12, 16, 24, and 32-port CSI-RS patterns and codebooks are not supported.",
    },
    {
        "name": "csirs_cdm_4_and_8_and_td_cdm",
        "dimension": "cdm_and_mapping",
        "spec_ref": "TS 38.211 Table 7.4.1.5.3-1 rows 5, 7, 8, 10..18 (cdm4-FD2-TD2 and cdm8-FD2-TD4)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:399-420",
        "reason": "OCUDU only generates no_CDM (1 port) and fd_CDM2 (2/4/8 ports); time-domain CDM4 and CDM8 CSI-RS patterns are never generated.",
    },
    {
        "name": "csirs_density_dot5_and_partial_bw",
        "dimension": "freq_domain",
        "spec_ref": "TS 38.211 §7.4.1.5.3 (frequency density dot5 even/odd PRBs & partial-BWP CSI-RS)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:370,392",
        "reason": "OCUDU hardcodes channel-measurement CSI-RS to freq_density=one across the full BWP; density=dot5 and partial-BWP frequency bands are not configurable.",
    },
    {
        "name": "csirs_subband_cqi_and_pmi",
        "dimension": "reporting",
        "spec_ref": "TS 38.214 §5.2.1.4 (subbandCQI and subbandPMI CSI reporting)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:750-751",
        "reason": "OCUDU hardcodes cqi_format_ind=wideband_cqi and pmi_format_ind=wideband_pmi; subband CQI/PMI reporting is not supported.",
    },
    {
        "name": "csirs_semi_persistent_csi_rs_and_reporting",
        "dimension": "reporting",
        "spec_ref": "TS 38.214 §5.2.1.4 (semiPersistent NZP-CSI-RS & MAC-CE activated SP-CSI on PUCCH/PUSCH)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:716-724",
        "reason": "OCUDU CLI11 only allows report_type in {periodic, aperiodic}; semi-persistent CSI-RS and SP-CSI reporting are not supported.",
    },
    {
        "name": "csirs_simultaneous_periodic_and_aperiodic_report",
        "dimension": "reporting",
        "spec_ref": "TS 38.214 §5.2.1.4 (concurrent periodic PUCCH + aperiodic PUSCH CSI-ReportConfigs)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:717-718",
        "reason": "OCUDU explicitly asserts 'Simultaneous periodic and aperiodic CSI reporting is not supported'.",
    },
    {
        "name": "csirs_aperiodic_nzp_and_zp_csi_rs",
        "dimension": "time_domain",
        "spec_ref": "TS 38.214 §5.1.6.1.2 / §5.1.4.2 (DCI-triggered aperiodic NZP-CSI-RS & aperiodic ZP-CSI-RS)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:290-310,364-377",
        "reason": "OCUDU always configures periodic NZP-CSI-RS and periodic ZP-CSI-RS even when report_type=aperiodic; DCI-triggered aperiodic NZP/ZP-CSI-RS is not supported.",
    },
    {
        "name": "csirs_report_quantities_l1_rsrp_sinr_none",
        "dimension": "reporting",
        "spec_ref": "TS 38.331 CSI-ReportConfig reportQuantity (cri-RSRP, ssb-Index-RSRP, cri-SINR, cri-RI-CQI, none)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:747",
        "reason": "OCUDU hardcodes report_qty_type = cri_ri_pmi_cqi; L1-RSRP, L1-SINR, and beam-management report quantities are not configurable.",
    },
    {
        "name": "csirs_type1_multipanel_and_mode2",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.214 §5.2.2.2.1-2 (Type-I codebookMode=2, Type-I Multi-Panel, custom N1/N2 geometries)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:662-708",
        "reason": "OCUDU hardcodes Type-I single-panel codebookMode=1 with fixed (N1,N2)=(2,1) for 4 ports and (4,1) for 8 ports.",
    },
    {
        "name": "csirs_type2_subband_amp_and_rel16_etype2",
        "dimension": "ports_and_codebook",
        "spec_ref": "TS 38.214 §5.2.2.2.3-5 (Type-II subbandAmplitude=true, Port Selection, Rel-16 eType-II)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:656-657",
        "reason": "OCUDU hardcodes subband_amplitude=false on Rel-15 Type-II and does not support Type-II Port Selection or Rel-16 eType-II.",
    },
    {
        "name": "csirs_group_based_beam_and_p1_repetition",
        "dimension": "beam_management",
        "spec_ref": "TS 38.214 §5.2.1.4 / §5.1.6.1.2 (groupBasedBeamReporting=enabled & NZP-CSI-RS repetition=on/off)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:762",
        "reason": "OCUDU hardcodes is_group_based_beam_reporting_enabled=false and exposes no P1/P2/P3 beam-sweeping CSI-RS repetition knob.",
    },
    {
        "name": "csirs_non_standard_slot_periodicities",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 CSI-ResourcePeriodicityAndOffset (slots4, 5, 8, 16, 32, 64, 320, 640)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:713-715",
        "reason": "OCUDU CLI11 restricts csi_rs_period to {10, 20, 40, 80} ms only.",
    },
    {
        "name": "csirs_custom_scrambling_id_and_power_ss",
        "dimension": "power_offset",
        "spec_ref": "TS 38.331 NZP-CSI-RS-Resource (custom scramblingID 0..1023 & powerControlOffsetSS -3/0/+3/+6 dB)",
        "ocudu_ref": "lib/scheduler/config/csi_helper.cpp:373",
        "reason": "OCUDU hardcodes scrambling_id = pci and does not expose custom CSI-RS scramblingID or powerControlOffsetSS.",
    },
    {
        "name": "csirs_10ms_period_gt_52_prbs",
        "dimension": "periodicity",
        "spec_ref": "TS 38.214 §5.1.6.1.1 (10 ms CSI-RS period when bandwidth > 52 PRBs)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:385-389",
        "reason": "OCUDU enforces TS 38.214 §5.1.6.1.1 rejecting csi_rs_period=10 ms whenever cell_bw_crbs > 52.",
    },
]


def build_plan(case):
    """Derive sample rate, PRB count and antenna counts for a CSI-RS conformance case."""
    cell_cfg = case["cell_cfg"]
    scs = int(cell_cfg["common_scs"])
    bw = int(cell_cfg["channel_bandwidth_MHz"])
    prb = derive.prb_count(scs, bw)
    mu = derive.numerology(scs)
    if prb is None or mu is None:
        return {"error": f"unsupported (scs={scs}, bw={bw})"}
    choice = derive.choose_rate(mu, prb)
    if choice is None:
        return {"error": f"OAI has no sample rate <= {derive.MAX_RATE} Msps for mu={mu}, prb={prb}"}
    srate, three_quarter = choice
    tx = int(cell_cfg.get("nof_antennas_dl", 1))
    rx = int(cell_cfg.get("nof_antennas_ul", 1))
    target = dict(cell_cfg, prb=prb)
    return {
        "config": {"cell_cfg": cell_cfg},
        "target": target,
        "srate": srate,
        "three_quarter": three_quarter,
        "tx_antennas": tx,
        "rx_antennas": rx,
    }


_UE_CSIRS = re.compile(
    r"DL Chan:.*?\bRI\s+(\d+)\s+"
    r"(?:CQI\s+(\d+)\s+CSI-RS RSRP\s+([+-]?\d+)\s+dBm|(CQI:\s*N/A))"
)
_GNB_CSI1 = re.compile(r"\[PHY\s*\].*\b(PUCCH|PUSCH):.*\bcsi1=([^\s,]*)")
_CODEBOOK = re.compile(r"Configuring the (Type-II?) codebook(?:\. Cause: ([^\n]+))?")

CSIRS_MIN_MEDIAN_RSRP_DBM = -60.0
CSIRS_MIN_MEDIAN_CQI = 12.0
CSIRS_MIN_NONZERO_CSI1_RATIO = 0.80


def _csi_reports(text, cfg):
    """Count every attempt, including OCUDU's invalid UCI payload (all twos)."""
    total = nonzero = invalid = transition_invalid = 0
    selected = cause = None
    channel = "PUSCH" if cfg.get("report_type") == "aperiodic" else "PUCCH"
    after_selection = False
    transition = False
    for line in text.splitlines():
        if "DCCH DL rrcRelease" in line or "CCCH DL rrcSetup" in line:
            transition = True
        elif "DCCH UL rrcReconfigurationComplete" in line:
            transition = False
        if "Configuring the Type-" in line and (selection := _CODEBOOK.search(line)):
            selected, cause = selection.groups()
            after_selection = False
        if "csi1=" not in line or not (match := _GNB_CSI1.search(line)):
            continue
        transport, bits = match.groups()
        total += 1
        if not re.fullmatch(r"[01]+", bits):
            invalid += 1
            transition_invalid += int(transition)
        elif "1" in bits:
            nonzero += 1
            if transport == channel and not transition:
                after_selection = True
    return {
        "gnb_csi1_total": total, "gnb_csi1_nonzero": nonzero, "gnb_csi1_invalid": invalid,
        "gnb_csi1_transition_invalid": transition_invalid, "gnb_csi1_active_invalid": invalid - transition_invalid,
        "codebook": selected,
        "codebook_reason": cause, "expected_channel": channel, "report_observed": after_selection,
    }


def check_csirs_detection(case, out_dir):
    """Verify UE CSI-RS RSRP/CQI/RI measurements and gNB decoded CSI reports."""
    csi_cfg = case["cell_cfg"].get("csi") or {}
    enabled = csi_cfg.get("csi_rs_enabled", True)
    ue_log = Path(out_dir) / "ue.log"
    gnb_log = Path(out_dir) / "gnb.log"
    ue_text = ue_log.read_text(errors="replace") if ue_log.is_file() else ""
    gnb_text = gnb_log.read_text(errors="replace") if gnb_log.is_file() else ""

    ue_matches = _UE_CSIRS.findall(ue_text)
    cqis = [int(c) for _, c, _, _ in ue_matches if c]
    rsrps = [int(r) for _, _, r, _ in ue_matches if r]
    ris = [int(ri) for ri, c, _, _ in ue_matches if c]
    na_count = sum(1 for _, _, _, na in ue_matches if na)

    reports = _csi_reports(gnb_text, csi_cfg)
    gnb_total = reports["gnb_csi1_total"]
    gnb_nonzero = reports["gnb_csi1_nonzero"]

    if not enabled:
        ok = len(rsrps) == 0 and gnb_total == 0
        summary = "CSI-RS disabled (no UE RSRP / gNB CSI)" if ok else (
            f"unexpected CSI-RS activity when disabled (ue_samples={len(rsrps)}, gnb_csi1={gnb_total})"
        )
        return {
            "enabled": False, "ue_samples": len(rsrps), "na_samples": na_count,
            "median_rsrp_dbm": None, "median_cqi": None, "max_ri": None,
            **reports,
            "ok": ok, "reason": "" if ok else summary, "summary": summary,
        }

    if not rsrps:
        reason = f"UE did not measure CSI-RS RSRP (CQI: N/A count={na_count}, gnb_csi1={gnb_total})"
        return {
            "enabled": True, "ue_samples": 0, "na_samples": na_count,
            "median_rsrp_dbm": None, "median_cqi": None, "max_ri": None,
            **reports,
            "ok": False, "reason": reason, "summary": reason,
        }

    med_rsrp = round(statistics.median(rsrps), 1)
    med_cqi = round(statistics.median(cqis), 1)
    max_ri = max(ris)
    tx_ant = int(case["cell_cfg"].get("nof_antennas_dl", 1))
    rx_ant = int(case["cell_cfg"].get("nof_antennas_ul", 1))
    # OAI UE computes RI for 2x2 MIMO (csi_rx.c:565); 4x4 RI computation is unimplemented upstream (returns RI=1).
    expected_ri = 2 if (tx_ant == 2 and rx_ant == 2) else 1

    failures = []
    if na_count > 0:
        failures.append(f"UE reported CQI: N/A {na_count} time(s)")
    if med_rsrp < CSIRS_MIN_MEDIAN_RSRP_DBM:
        failures.append(f"median CSI-RS RSRP {med_rsrp:.1f} dBm < {CSIRS_MIN_MEDIAN_RSRP_DBM:.1f} dBm")
    if med_cqi < CSIRS_MIN_MEDIAN_CQI:
        failures.append(f"median CQI {med_cqi:.1f} < {CSIRS_MIN_MEDIAN_CQI:.1f}")
    if max_ri < expected_ri:
        failures.append(f"max RI {max_ri} < expected {expected_ri} for {tx_ant}T{rx_ant}R")
    limit = min(tx_ant, int(case["cell_cfg"].get("pdsch", {}).get("max_rank", tx_ant)))
    if max_ri > limit:
        failures.append(f"max RI {max_ri} exceeds rank limit {limit}")
    if csi_cfg.get("type2_codebook_enabled") and reports["codebook"] != "Type-II":
        failures.append("Type-II not negotiated (" + (reports["codebook_reason"] or "no selection evidence") + ")")
    if gnb_nonzero and not reports["report_observed"]:
        failures.append(f"no non-zero CSI-Part1 on {reports['expected_channel']} after configuration")
    if gnb_nonzero == 0:
        failures.append(f"no non-zero gNB CSI-Part1 reports decoded (total={gnb_total})")
    elif gnb_nonzero / gnb_total < CSIRS_MIN_NONZERO_CSI1_RATIO:
        failures.append(
            f"non-zero gNB CSI-Part1 ratio {gnb_nonzero}/{gnb_total} < {CSIRS_MIN_NONZERO_CSI1_RATIO:.0%}"
        )

    ok = not failures
    summary = f"CSI-RS RSRP={med_rsrp:.0f}dBm CQI={med_cqi:.0f} RI={max_ri} csi1={gnb_nonzero}/{gnb_total}"
    if reports["gnb_csi1_invalid"]:
        summary += f" invalid={reports['gnb_csi1_invalid']} (transition={reports['gnb_csi1_transition_invalid']})"
    reason = "" if ok else f"CSI-RS detection check failed ({'; '.join(failures)})"
    return {
        "enabled": True, "ue_samples": len(rsrps), "na_samples": na_count,
        "median_rsrp_dbm": med_rsrp, "median_cqi": med_cqi, "max_ri": max_ri,
        **reports,
        "ok": ok, "reason": reason, "summary": summary,
    }


def apply_csirs_check(res, case, out_dir):
    csirs_res = check_csirs_detection(case, out_dir)
    res["csirs_check"] = csirs_res
    res.setdefault("checks", {})["CSI-RS detection"] = csirs_res["ok"]
    if res["state"] == "PASS" and not csirs_res["ok"]:
        res["state"] = "INCOMPLETE"
        res["reason"] = csirs_res["reason"]
    return res


def run_csirs_case(case, out_dir, duration, core=False, payload_duration=3.0,
                   container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "state": "SKIP", "reason": plan["error"],
            "checks": {}, "milestones": {}, "derived": None, "cell": None, "exit_codes": [],
        }
    row = {"name": case["name"], "files": ["csirs_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    return apply_csirs_check(res, case, out_dir)


def _detail_with_csirs(item):
    base = (payload.format_summary(item.get("payload"))
            if item["state"] == "PASS" and item.get("payload")
            else (item.get("reason") or "-"))
    csirs_summary = (item.get("csirs_check") or {}).get("summary")
    if item["state"] == "PASS" and csirs_summary:
        return f"{base}; {csirs_summary}" if base and base != "-" else csirs_summary
    return base


def report(verdicts, out_dir):
    lines = [
        "# CSI-RS Conformance Suite Report",
        "",
        "## Runnable CSI-RS Test Cases",
        "",
        "| case | dimension | cell | state | detail |",
        "|---|---|---|---|---|",
    ]
    for item in verdicts:
        run = item.get("run") or {}
        cell_str = (f"n{run['band']} {run['bandwidth_mhz']}M/{run['scs_khz']}k "
                    f"{run['antennas']}") if run.get("band") else "-"
        detail = _detail_with_csirs(item)
        lines.append(
            f"| `{item['case']}` | `{item.get('dimension', '-')}` | {cell_str} | "
            f"**{item['state']}** | {detail.splitlines()[0][:220]} |"
        )

    summary = {}
    for item in verdicts:
        summary[item["state"]] = summary.get(item["state"], 0) + 1
    totals = "Totals: " + ", ".join(f"{k} {v}" for k, v in sorted(summary.items()))

    lines += [
        "",
        totals,
        "",
        f"## 3GPP CSI-RS Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "csirs_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:32s} {_detail_with_csirs(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported CSI-RS cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated CSI-RS case names")
    parser.add_argument("--dimension", default="", help="filter by CSI-RS dimension")
    parser.add_argument("--core", action="store_true",
                        help="attach each case to local Open5GS 5GC with bi-directional ping/iperf3")
    parser.add_argument("--duration", type=float, default=None,
                        help="UE attach timeout in seconds (default: 12, or 20 with --core)")
    parser.add_argument("--payload-duration", type=float,
                        default=float(os.getenv("PAYLOAD_DURATION", 3.0)),
                        help="seconds per direction (UL, then DL) in --core mode")
    parser.add_argument("--payload-tool", choices=("auto", "iperf3", "python"),
                        default=os.getenv("PAYLOAD_TOOL", "auto"))
    parser.add_argument("--container", default=payload.DEFAULT_CONTAINER)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--record", type=Path, default=None)
    parser.add_argument("--list", action="store_true",
                        help="list all runnable and OCUDU-unsupported CSI-RS cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable CSI-RS Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:32s} [{case['dimension']:19s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP CSI-RS Cases ({len(OCUDU_UNSUPPORTED)}) ===")
        for idx, u in enumerate(OCUDU_UNSUPPORTED, 1):
            print(f"{idx:2d}. {u['name']:46s} [{u['dimension']:18s}] {u['reason']}")
        return 0

    if opts.duration is None:
        opts.duration = float(os.getenv("DURATION", 20.0 if opts.core else 12.0))

    selected = list(RUNNABLE_CASES)
    if opts.dimension:
        selected = [c for c in selected if c["dimension"] == opts.dimension]
    if opts.cases:
        wanted = {name.strip() for name in opts.cases.split(",") if name.strip()}
        selected = [c for c in selected if c["name"] in wanted]
    if not selected:
        print("no CSI-RS case selected", file=sys.stderr)
        return 2

    if opts.core:
        ready, err = link.core_status()
        if not ready:
            print(err, file=sys.stderr)
            return 2
        cap_ok, cap_err = payload.check_ue_caps(matrix.UE_BIN)
        if not cap_ok:
            print(cap_err, file=sys.stderr)
            return 2

    with Path(__file__).open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        opts.out.mkdir(parents=True, exist_ok=True)
        verdicts = []
        for case in selected:
            print(f"== {case['name']} [{case['dimension']}]", flush=True)
            out_dir = opts.out / case["name"]
            if out_dir.exists():
                shutil.rmtree(out_dir)
            item = run_csirs_case(case, out_dir, opts.duration, core=opts.core,
                                  payload_duration=opts.payload_duration,
                                  container=opts.container, payload_tool=opts.payload_tool)
            (out_dir / "verdict.json").write_text(json.dumps(item, indent=2) + "\n")
            verdicts.append(item)
            print(f"   {item['state']}: {matrix._detail(item)}", flush=True)
            if opts.core:
                time.sleep(1.0)
        for line in report(verdicts, opts.out):
            print(line, flush=True)
        rec = opts.record or (opts.out / "verdicts.json")
        rec.parent.mkdir(parents=True, exist_ok=True)
        rec.write_text(json.dumps({"cases": verdicts, "ocudu_unsupported": OCUDU_UNSUPPORTED}, indent=2) + "\n")

    failed = [item for item in verdicts if item["state"] not in ("PASS", "SKIP")]
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
