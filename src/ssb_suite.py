#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP SSB conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP SSB dimension supported by the pinned OCUDU snapshot, and keeps an
explicit ledger of 3GPP SSB configurations that OCUDU itself cannot run.
"""

import argparse
import copy
import fcntl
import json
import os
from pathlib import Path
import shutil
import sys
import time

import derive
import link
import matrix
import payload
import phy_checks

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "results/ssb"

# Common base cells (all ZMQ-compatible with OAI nrUE, <= 122.88 Msps).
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

# 20-slot (10 ms) TDD pattern at 30 kHz: 10 DL slots cover SSB 0..7 and Type0-CSS,
# while 9 UL slots keep OCUDU's default SRS slot_offset > max(min_k1, max_k2).
_TDD_20_SLOTS = {
    "dl_ul_tx_period": 20,
    "nof_dl_slots": 10,
    "nof_dl_symbols": 6,
    "nof_ul_slots": 9,
    "nof_ul_symbols": 4,
}

# 10-slot (1.25 ms) TDD pattern at 120 kHz FR2; slots 8..9 UL match default FR2 PRACH index 112.
_TDD_FR2_10_SLOTS = {
    "dl_ul_tx_period": 10,
    "nof_dl_slots": 7,
    "nof_dl_symbols": 6,
    "nof_ul_slots": 2,
    "nof_ul_symbols": 4,
}


def _cell(base, **overrides):
    return derive.merge(base, overrides)


# --- Runnable SSB conformance cases ------------------------------------------

RUNNABLE_CASES = [
    {
        "name": "ssb_case_c_baseline",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 (Case C >3GHz, L_max=8)",
        "description": "Baseline n78 20 MHz 30 kHz Case C, k_SSB=0, offsetToPointA=0, period=10 ms, ssb_index=0",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78),
    },
    {
        "name": "ssb_period_5ms",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 ssb-periodicityServingCell=ms5, TS 38.212 §7.1.1 (hrf=1)",
        "description": "5 ms SSB periodicity exercising both even (hrf=0) and odd (hrf=1) half-frames",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, ssb={"ssb_period": 5}),
    },
    {
        "name": "ssb_period_20ms",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 ssb-periodicityServingCell=ms20",
        "description": "20 ms SSB periodicity",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, ssb={"ssb_period": 20}),
    },
    {
        "name": "ssb_case_a_15khz",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 (Case A 15 kHz, L_max=4)",
        "description": "Band n3 20 MHz 15 kHz FDD Case A ({2,8}+14n), L_max=4, k_SSB=6, offsetToPointA=5",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N3),
    },
    {
        "name": "ssb_case_a_odd_kssb",
        "dimension": "k_ssb",
        "spec_ref": "TS 38.211 §7.4.3.1 (15 kHz odd k_SSB=11)",
        "description": "Band n41 20 MHz 15 kHz TDD Case A with odd k_SSB=11 (max 15 kHz k_SSB, 21 CRB span)",
        "expect": "attach",
        "cell_cfg": {
            "dl_arfcn": 518601, "band": 41, "channel_bandwidth_MHz": 20, "common_scs": 15,
            "plmn": "00101", "tac": 7, "pci": 1,
        },
    },
    {
        "name": "ssb_case_b_30khz",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 (Case B 30 kHz, {4,8,16,20}+28n, L_max=4)",
        "description": "Band n5 20 MHz 30 kHz FDD Case B, L_max=4, k_SSB=22",
        "expect": "attach",
        "cell_cfg": {
            "dl_arfcn": 176300, "band": 5, "channel_bandwidth_MHz": 20, "common_scs": 30,
            "plmn": "00101", "tac": 7, "pci": 1,
        },
    },
    {
        "name": "ssb_case_c_below_1p88ghz",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 (Case C unpaired <1.88 GHz, L_max=4)",
        "description": "Band n50 (1.475 GHz) 20 MHz 30 kHz TDD Case C below 1.88 GHz cutoff (L_max=4)",
        "expect": "attach",
        "cell_cfg": {
            "dl_arfcn": 295000, "band": 50, "channel_bandwidth_MHz": 20, "common_scs": 30,
            "plmn": "00101", "tac": 7, "pci": 1,
        },
    },
    {
        "name": "ssb_case_c_1p88_to_2p4ghz",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 Rel-16 (Case C unpaired 1.88-2.4 GHz, L_max=8)",
        "description": "Band n40 (2.35 GHz) 20 MHz 30 kHz TDD Case C between 1.88 and 2.4 GHz (ssb_index=0)",
        "expect": "attach",
        "cell_cfg": {
            "dl_arfcn": 470000, "band": 40, "channel_bandwidth_MHz": 20, "common_scs": 30,
            "plmn": "00101", "tac": 7, "pci": 1,
        },
    },
    {
        "name": "ssb_case_c_1p88_to_2p4ghz_idx5",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 Rel-16 (Case C unpaired 1.88-2.4 GHz, L_max=8, ssb_index=5)",
        "description": "Band n40 (2.35 GHz) transmitting ssb_index=5 (>= 4) to exercise Rel-16 L_max=8 vs Rel-15 L_max=4",
        "expect": "attach",
        "cell_cfg": {
            "dl_arfcn": 470000, "band": 40, "channel_bandwidth_MHz": 20, "common_scs": 30,
            "plmn": "00101", "tac": 7, "pci": 1,
            "tdd_ul_dl_cfg": _TDD_20_SLOTS,
            "ssb": {"beams": [{"ssb_index": 5}]},
        },
    },
    {
        "name": "ssb_case_c_2p4_to_3ghz",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 (Case C unpaired 2.4-3 GHz, L_max=8, <3GHz sync raster)",
        "description": "Band n41 (2.593 GHz) 20 MHz 30 kHz TDD Case C with N/M sync raster and L_max=8",
        "expect": "attach",
        "cell_cfg": {
            "dl_arfcn": 518598, "band": 41, "channel_bandwidth_MHz": 20, "common_scs": 30,
            "plmn": "00101", "tac": 7, "pci": 1,
        },
    },
    {
        "name": "ssb_case_d_fr2_120khz",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 (Case D FR2 120 kHz, L_max=64)",
        "description": "Band n257 (27.5 GHz) 100 MHz 120 kHz FR2 TDD Case D ({4,8,16,20}+28n), k_SSB=1, offset=20",
        "expect": "attach",
        "cell_cfg": {
            "dl_arfcn": 2070833, "band": 257, "channel_bandwidth_MHz": 100, "common_scs": 120,
            "plmn": "00101", "tac": 7, "pci": 1,
            "tdd_ul_dl_cfg": _TDD_FR2_10_SLOTS,
        },
    },
    {
        "name": "ssb_kssb_10_low",
        "dimension": "k_ssb",
        "spec_ref": "TS 38.211 §7.4.3.1 (k_SSB=10 < 16, 21 CRB span)",
        "description": "n78 dl_arfcn=632642 deriving k_SSB=10 (a_bar_{A+5}=0) and offsetToPointA=6",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, dl_arfcn=632642),
    },
    {
        "name": "ssb_kssb_16_msb",
        "dimension": "k_ssb",
        "spec_ref": "TS 38.212 §7.1.1 (k_SSB=16, PBCH 5th bit a_bar_{A+5}=1)",
        "description": "n78 dl_arfcn=632636 deriving k_SSB=16 (MIB ssb-SubcarrierOffset=0 + PBCH MSB=1)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, dl_arfcn=632636),
    },
    {
        "name": "ssb_kssb_22_max",
        "dimension": "k_ssb",
        "spec_ref": "TS 38.211 §7.4.3.1, TS 38.212 §7.1.1 (k_SSB=22)",
        "description": "n78 dl_arfcn=632630 deriving k_SSB=22 (max OCUDU 30 kHz k_SSB, PBCH MSB=1)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, dl_arfcn=632630),
    },
    {
        "name": "ssb_index_1_lmax8",
        "dimension": "ssb_index",
        "spec_ref": "TS 38.213 §4.1 (single non-zero ssb_index=1, L_max=8)",
        "description": "n78 transmitting only SSB index 1 (slot 0 symbol 8, PBCH DMRS/scrambling i_SSB=1)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, ssb={"beams": [{"ssb_index": 1}]}),
    },
    {
        "name": "ssb_index_7_lmax8",
        "dimension": "ssb_index",
        "spec_ref": "TS 38.213 §4.1 (max FR1 ssb_index=7, L_max=8)",
        "description": "n78 transmitting only SSB index 7 (slot 3 symbol 8, i_SSB=0b111)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, tdd_ul_dl_cfg=_TDD_20_SLOTS, ssb={"beams": [{"ssb_index": 7}]}),
    },
    {
        "name": "ssb_index_3_lmax4",
        "dimension": "ssb_index",
        "spec_ref": "TS 38.213 §4.1 (max ssb_index=3, L_max=4)",
        "description": "Band n3 15 kHz transmitting only SSB index 3 (slot 1 symbol 8, 2-bit L_max=4 index)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N3, ssb={"beams": [{"ssb_index": 3}]}),
    },
    {
        "name": "ssb_multi_2beams",
        "dimension": "multi_ssb",
        "spec_ref": "TS 38.331 ssb-PositionsInBurst (2 SSBs: [0, 1])",
        "description": "n78 2T2R transmitting 2 SSBs [0, 1] in one burst",
        "expect": "attach",
        "cell_cfg": _cell(
            _BASE_N78,
            nof_antennas_dl=2,
            nof_antennas_ul=2,
            ssb={"beams": [{"ssb_index": 0}, {"ssb_index": 1}]},
        ),
    },
    {
        "name": "ssb_multi_4beams",
        "dimension": "multi_ssb",
        "spec_ref": "TS 38.331 ssb-PositionsInBurst (4 SSBs: [0..3])",
        "description": "n78 4T4R transmitting 4 SSBs [0, 1, 2, 3] across slots 0-1",
        "expect": "attach",
        "cell_cfg": _cell(
            _BASE_N78,
            nof_antennas_dl=4,
            nof_antennas_ul=4,
            tdd_ul_dl_cfg=_TDD_20_SLOTS,
            ssb={"beams": [{"ssb_index": i} for i in range(4)]},
        ),
    },
    {
        "name": "ssb_multi_8beams",
        "dimension": "multi_ssb",
        "spec_ref": "TS 38.331 ssb-PositionsInBurst (full 8-SSB burst [0..7])",
        "description": "n78 4T4R (single_panel_two_one) transmitting all 8 SSBs [0..7] in slots 0-3",
        "expect": "attach",
        "cell_cfg": _cell(
            _BASE_N78,
            nof_antennas_dl=4,
            nof_antennas_ul=4,
            tx_ant_topology="single_panel_two_one",
            tdd_ul_dl_cfg=_TDD_20_SLOTS,
            ssb={"beams": [{"ssb_index": i} for i in range(8)]},
        ),
    },
    {
        "name": "ssb_pci_0",
        "dimension": "pci",
        "spec_ref": "TS 38.211 §7.4.2.1/7.4.1.4.1 (PCI=0: mod3=0, mod4=0)",
        "description": "Lower boundary PCI=0 (N_ID^(1)=0, N_ID^(2)=0, PBCH DMRS v=0)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, pci=0),
    },
    {
        "name": "ssb_pci_2",
        "dimension": "pci",
        "spec_ref": "TS 38.211 §7.4.2.1/7.4.1.4.1 (PCI=2: mod3=2, mod4=2)",
        "description": "PCI=2 (N_ID^(2)=2, PBCH DMRS shift v=2)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, pci=2),
    },
    {
        "name": "ssb_pci_3",
        "dimension": "pci",
        "spec_ref": "TS 38.211 §7.4.1.4.1 (PCI=3: mod3=0, mod4=3)",
        "description": "PCI=3 (PBCH DMRS shift v=3, completing all 4 v in {0,1,2,3})",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, pci=3),
    },
    {
        "name": "ssb_pci_1007",
        "dimension": "pci",
        "spec_ref": "TS 38.211 §7.4.2.1 (PCI=1007 max: N_ID^(1)=335, N_ID^(2)=2)",
        "description": "Upper boundary PCI=1007 (max 3GPP PCI)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, pci=1007),
    },
    {
        "name": "ssb_dmrs_typea_pos3",
        "dimension": "mib_fields",
        "spec_ref": "TS 38.331 MIB dmrs-TypeA-Position=pos3",
        "description": "MIB dmrs-TypeA-Position=pos3 (triggered by coreset1_duration=3)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, pdcch={"dedicated": {"coreset1_duration": 3}}),
    },
    {
        "name": "ssb_coreset0_ss0_offset",
        "dimension": "mib_fields",
        "spec_ref": "TS 38.213 Table 13-4/13-11 (coreset0_index=10, ss0_index=9)",
        "description": "Non-default MIB pdcch-ConfigSIB1: coreset0_index=10 (48 RBs, 1 sym, offsetToPointA=24), ss0_index=9 (O=5, M=2)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, pdcch={"common": {"coreset0_index": 10, "ss0_index": 9}}),
    },
    {
        "name": "ssb_ss0_nonzero_sym",
        "dimension": "mib_fields",
        "spec_ref": "TS 38.213 Table 13-11 row 10 (ss0_index=10, first_symbol=1)",
        "description": "MIB searchSpaceZero=10 placing Type0-PDCCH CORESET#0 at symbol 1 instead of symbol 0",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, pdcch={"common": {"ss0_index": 10}}),
    },
    {
        "name": "ssb_prach_ro_half",
        "dimension": "prach_ssb",
        "spec_ref": "TS 38.331 ssb-perRACH-Occasion=oneHalf",
        "description": "Fractional PRACH-to-SSB mapping: nof_ssb_per_ro=1/2",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, prach={"nof_ssb_per_ro": "1/2"}),
    },
    {
        "name": "ssb_prach_ro_eighth",
        "dimension": "prach_ssb",
        "spec_ref": "TS 38.331 ssb-perRACH-Occasion=oneEighth",
        "description": "Minimum fractional PRACH-to-SSB mapping: nof_ssb_per_ro=1/8",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, prach={"nof_ssb_per_ro": "1/8"}),
    },
    {
        "name": "ssb_pss_sss_3db_power",
        "dimension": "power",
        "spec_ref": "TS 38.213 §4.1 (PSS-to-SSS EPRE +3 dB), TS 38.331 ss-PBCH-BlockPower=-40 dBm",
        "description": "+3 dB PSS-to-SSS EPRE ratio and low ss-PBCH-BlockPower (-40 dBm)",
        "expect": "attach",
        "cell_cfg": _cell(_BASE_N78, ssb={"pss_to_sss_epre_db": 3, "ssb_block_power_dbm": -40}),
    },
    {
        "name": "ssb_mib_cell_barred",
        "dimension": "mib_fields",
        "spec_ref": "TS 38.331 MIB cellBarred=barred, intraFreqReselection=notAllowed",
        "description": "Negative test: MIB cellBarred=barred; UE must decode MIB, reject cell, and NOT send PRACH",
        "expect": "barred",
        "cell_cfg": _cell(_BASE_N78, cell_barred=True, intra_freq_reselection=False),
    },
]

# --- 3GPP SSB cases that OCUDU cannot run (verified against OCUDU source) ----

OCUDU_UNSUPPORTED = [
    {
        "name": "ssb_mixed_numerology",
        "dimension": "numerology",
        "spec_ref": "TS 38.211 §7.4.3.1, TS 38.213 §13 (ssb_scs != common_scs)",
        "ocudu_ref": "du_high_config_validator.cpp:2130-2135, du_cell_config_validation.cpp:350, ssb_mapping.cpp:55",
        "reason": "OCUDU rejects ssb_scs != common_scs (e.g. 15 kHz SSB in 30 kHz carrier, 30 kHz SSB in 15 kHz carrier, 120 kHz SSB in 60 kHz FR2 carrier).",
    },
    {
        "name": "ssb_case_e_240khz",
        "dimension": "pattern_case",
        "spec_ref": "TS 38.213 §4.1 (Case E, 240 kHz SSB SCS, L_max=64)",
        "ocudu_ref": "du_cell_config_validation.cpp:358-359, ssb_scheduler.cpp:74-76",
        "reason": "OCUDU enforces SSB SCS == 120 kHz for FR2 and has no scheduler handler for Case E (240 kHz).",
    },
    {
        "name": "ssb_period_40_80_160ms",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 ssb-periodicityServingCell in {ms40, ms80, ms160}",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:606-608",
        "reason": "OCUDU CLI11 schema restricts cell_cfg.ssb.ssb_period to {5, 10, 20} ms (even though ssb_periodicity enum declares ms40/ms80/ms160).",
    },
    {
        "name": "ssb_odd_kssb_30khz",
        "dimension": "k_ssb",
        "spec_ref": "TS 38.211 §7.4.3.1 (FR1 30 kHz odd k_SSB in {1, 3, ..., 23})",
        "ocudu_ref": "du_cell_config_validation.cpp:411, ssb_freq_position_generator.cpp:204-209",
        "reason": "OCUDU PHY requires SSB subcarriers aligned to the 30 kHz CRB grid, enforcing k_SSB % 2 == 0 on 30 kHz.",
    },
    {
        "name": "ssb_no_sib1_gscn_redirect",
        "dimension": "k_ssb",
        "spec_ref": "TS 38.213 §13 (k_SSB in 24..31 FR1 or 12..15 FR2, MIB pdcch-ConfigSIB1 GSCN offset)",
        "ocudu_ref": "du_cell_config_validation.cpp:394,409, ssb_freq_position_generator.cpp:240-356",
        "reason": "OCUDU caps k_SSB <= 11 (15 kHz) / 23 (30 kHz) and always auto-derives a SIB1-bearing GSCN.",
    },
    {
        "name": "ssb_fr2_index_8_to_63",
        "dimension": "ssb_index",
        "spec_ref": "TS 38.212 §7.1.1 (FR2 L_max=64 ssb_index in 8..63, PBCH payload 3 MSB bits)",
        "ocudu_ref": "du_cell_config_validation.cpp:364-368",
        "reason": "OCUDU DU cell validation caps every transmitted SSB index strictly below MAX_NOF_SS0_SSB_CANDIDATES (= 8), even on FR2.",
    },
    {
        "name": "ssb_hrf1_only_period_ge_10ms",
        "dimension": "half_frame",
        "spec_ref": "TS 38.213 §4.1 (half-frame bit hrf=1 alone for period >= 10 ms)",
        "ocudu_ref": "ssb_scheduler.cpp:52-55",
        "reason": "OCUDU schedules SSB bursts starting at slot 0 of each ssb_period (hrf=0); hrf=1 is only emitted alongside hrf=0 when ssb_period == 5 ms.",
    },
    {
        "name": "ssb_coreset0_mux_pattern2_3",
        "dimension": "mib_fields",
        "spec_ref": "TS 38.213 Tables 13-7..13-10 (SSB/CORESET#0 Multiplexing Pattern 2 and Pattern 3)",
        "ocudu_ref": "pdcch_type0_helpers.cpp:29",
        "reason": "OCUDU scheduler asserts coreset0_param.pattern == mplx_pattern1; Pattern 2 and Pattern 3 are unsupported.",
    },
    {
        "name": "ssb_fr1_ss0_start_sym_ge_2",
        "dimension": "mib_fields",
        "spec_ref": "TS 38.213 Table 13-11 rows 11, 13, 15 (CORESET#0 first symbol = 2 with duration >= 2)",
        "ocudu_ref": "ssb_freq_position_generator.cpp:131-135, scheduler PDSCH S validation",
        "reason": "OCUDU rejects CORESET#0 configurations whose start_symbol + duration pushes PDSCH start S > 3 (e.g. ss0_index=15 fails with 'Invalid PDSCH S (4 > 3)').",
    },
    {
        "name": "ssb_prach_nof_ssb_per_ro_gt_1",
        "dimension": "prach_ssb",
        "spec_ref": "TS 38.331 ssb-perRACH-Occasion in {two, four, eight, sixteen}",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1866-1879",
        "reason": "OCUDU CLI11 only allows nof_ssb_per_ro in {1/8, 1/4, 1/2, 1}; multiple SSBs sharing one RACH occasion are unsupported.",
    },
    {
        "name": "ssb_multi_ssb_fractional_ro_or_fdm",
        "dimension": "prach_ssb",
        "spec_ref": "TS 38.213 §8.1 (multi-SSB with nof_ssb_per_ro < 1, msg1_fdm > 1, or Other-SI on SS#0)",
        "ocudu_ref": "du_cell_config_validation.cpp:370-389",
        "reason": "With >1 transmitted SSB, OCUDU requires nof_ssb_per_ro == 1, msg1_fdm == 1, and no SI messages scheduled on SearchSpace#0.",
    },
    {
        "name": "ssb_per_ssb_phy_beamforming",
        "dimension": "beamforming",
        "spec_ref": "TS 38.213 §4.1 (distinct PHY precoding/beam weights per SSB index)",
        "ocudu_ref": "ssb_configuration.h:168-170",
        "reason": "OCUDU notes 'The beams are not honoured by the PHY yet: every SSB is transmitted on the same beam.'",
    },
    {
        "name": "ssb_nru_shared_spectrum_qcl",
        "dimension": "shared_spectrum",
        "spec_ref": "TS 38.213 §4.1 Rel-16 NR-U (L_max in {10, 20}, ssb-PositionQCL-Relation Q, n46 10 MHz)",
        "ocudu_ref": "ssb_configuration.h:40, du_high_config_validator.cpp:1661-1664",
        "reason": "OCUDU ssb_bitmap_t only supports L_max in {4, 8, 64} with no NR-U QCL relation, and restricts band n46 to >= 20 MHz.",
    },
]


def build_plan(case):
    """Turn a runnable SSB case definition into a `matrix.run_cell`-compatible plan."""
    cell_cfg = copy.deepcopy(case["cell_cfg"])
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


def _barred_verdict(case, out_dir, started, stop_codes, derived, cell, run_spec):
    """Evaluate the negative MIB cellBarred test case."""
    gnb_text = matrix.read(out_dir / "gnb.log") + matrix.read(out_dir / "gnb.stdout")
    ue_text = matrix.read(out_dir / "ue.log")
    reached = {
        "cell up": "Cell pci=" in gnb_text,
        "SSB derived": "SSB derived parameters" in gnb_text,
        "MIB barred detected": "Cell is barred" in ue_text,
        "no PRACH": "PRACH" not in gnb_text,
        "no RRC connected": "NR_RRC_CONNECTED" not in ue_text,
    }
    fatal = matrix._failure(gnb_text) or matrix._failure(ue_text)
    if fatal:
        state, reason = "FAIL", fatal
    elif not started:
        state, reason = "FAIL", "the gNB did not activate a cell"
    elif derived is None:
        state, reason = "FAIL", "could not parse cell parameters from gNB output"
    elif not all(code == 0 for code in stop_codes if code is not None):
        state, reason = "FAIL", f"unexpected exit codes {stop_codes}"
    elif all(reached.values()):
        state, reason = "PASS", "UE detected MIB cellBarred and stayed uncamped (no PRACH)"
    else:
        state = "INCOMPLETE"
        if not reached["MIB barred detected"]:
            reason = "UE did not report 'Cell is barred' from MIB"
        elif not reached["no PRACH"]:
            reason = "UE ignored MIB cellBarred and transmitted PRACH"
        else:
            reason = "UE ignored MIB cellBarred and reached RRC_CONNECTED"
    return {
        "case": case["name"],
        "dimension": case["dimension"],
        "spec_ref": case["spec_ref"],
        "note": case["description"],
        "expect": case["expect"],
        "state": state,
        "reason": reason,
        "checks": reached,
        "milestones": reached,
        "derived": derived,
        "cell": cell,
        "run": run_spec,
        "exit_codes": stop_codes,
    }


def run_ssb_case(case, out_dir, duration, core=False, payload_duration=3.0,
                 container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "expect": case["expect"],
            "state": "SKIP", "reason": plan["error"], "checks": {}, "milestones": {},
            "derived": None, "cell": None, "exit_codes": [],
        }

    if case["expect"] == "barred":
        ports = matrix.free_ports(plan["tx_antennas"] + plan["rx_antennas"])
        gnb_tx = ports[:plan["tx_antennas"]]
        ue_tx = ports[plan["tx_antennas"]:]
        overlay = matrix._core_overlay() if core else None
        config = derive.runnable_config(plan["config"], plan["srate"], gnb_tx, ue_tx, out_dir,
                                        no_core=not core, core_overlay=overlay)
        derive.dump(config, out_dir / "gnb.yml")
        procs = [matrix.Proc([str(matrix.BUILD / "apps/gnb/gnb"), "-c", "gnb.yml"],
                             out_dir, out_dir / "gnb.stdout")]
        derived, cell, started = None, None, False
        try:
            started = matrix.wait_for(procs, "Cell pci=")
            if started:
                matrix.wait_for(procs, "SSB derived parameters", timeout=10.0,
                                files=[out_dir / "gnb.log"])
                cells = derive.parse_cells(matrix.read(out_dir / "gnb.stdout"),
                                           matrix.read(out_dir / "gnb.log"))
                if cells:
                    cell = derive.complete(cells[0], plan["target"])
                    derived = derive.ue_args(cell)
                    ue = matrix.Proc(
                        matrix.ue_command(derived, plan["three_quarter"],
                                          {"ue_tx": ue_tx, "gnb_tx": gnb_tx}),
                        out_dir, out_dir / "ue.log",
                        env={"LD_LIBRARY_PATH": str(matrix.UE_BIN.parent)},
                    )
                    procs.append(ue)
                    # Wait briefly after MIB barred appears (or full duration) to ensure no PRACH.
                    observe = min(duration, 10.0)
                    deadline = time.monotonic() + observe
                    while time.monotonic() < deadline and all(p.alive() for p in procs):
                        if "Cell is barred" in matrix.read(out_dir / "ue.log"):
                            time.sleep(2.0)
                            break
                        time.sleep(0.2)
        finally:
            stop_codes = [proc.stop() for proc in reversed(procs)]
        return _barred_verdict(case, out_dir, started, stop_codes, derived, cell, matrix.spec(plan))

    row = {"name": case["name"], "files": ["ssb_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    res["expect"] = case["expect"]
    return phy_checks.apply(res, case, out_dir, "ssb")


def report(verdicts, out_dir):
    lines = [
        "# SSB Conformance Suite Report",
        "",
        "## Runnable SSB Test Cases",
        "",
        "| case | dimension | cell | k_SSB / offset | state | detail |",
        "|---|---|---|---|---|---|",
    ]
    for item in verdicts:
        run = item.get("run") or {}
        cell_str = (f"n{run['band']} {run['bandwidth_mhz']}M/{run['scs_khz']}k "
                    f"{run['antennas']}") if run.get("band") else "-"
        c = item.get("cell") or {}
        k_off = f"{c.get('k_ssb', '-')}/{c.get('offset_to_point_a', '-')}" if c else "-"
        detail = (payload.format_summary(item.get("payload"))
                  if item["state"] == "PASS" and item.get("payload")
                  else (item.get("reason") or "-"))
        lines.append(
            f"| `{item['case']}` | `{item.get('dimension', '-')}` | {cell_str} | "
            f"{k_off} | **{item['state']}** | {detail.splitlines()[0][:150]} |"
        )

    summary = {}
    for item in verdicts:
        summary[item["state"]] = summary.get(item["state"], 0) + 1
    totals = "Totals: " + ", ".join(f"{k} {v}" for k, v in sorted(summary.items()))

    lines += [
        "",
        totals,
        "",
        f"## 3GPP SSB Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "ssb_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:28s} {matrix._detail(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported SSB cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated SSB case names")
    parser.add_argument("--dimension", default="", help="filter by SSB dimension")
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
                        help="list all runnable and OCUDU-unsupported SSB cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable SSB Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:28s} [{case['dimension']:13s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP SSB Cases ({len(OCUDU_UNSUPPORTED)}) ===")
        for idx, u in enumerate(OCUDU_UNSUPPORTED, 1):
            print(f"{idx:2d}. {u['name']:34s} [{u['dimension']:15s}] {u['reason']}")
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
        print("no SSB case selected", file=sys.stderr)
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
            item = run_ssb_case(case, out_dir, opts.duration, core=opts.core,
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
