#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP PRACH conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP PRACH dimension supported by the pinned OCUDU snapshot
(long formats 0/1/2/3 and short formats A1/A3/B4/C0/C2 across TDD 30 kHz and
FDD 15 kHz; root sequence indices including wrap-around; zero correlation zone
N_CS; msg1-FrequencyStart & PRACH guardbands; ssb-perRACH-Occasion {1/8..1};
preamble partitioning & CFRA; ra-ResponseWindow; fixed Msg3 MCS; PRACH power
control, ramping & backoff indicator; and Rel-16 2-step RACH MsgA/MsgB), and
records 3GPP PRACH features that OCUDU cannot run.
"""

import argparse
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
OUT = ROOT.parent / "results/prach"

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

_TDD_UL_9SLOTS = {
    "dl_ul_tx_period": 20,
    "nof_dl_slots": 10,
    "nof_dl_symbols": 6,
    "nof_ul_slots": 9,
    "nof_ul_symbols": 4,
}


def _cell(base, *overrides):
    return derive.merge(base, *overrides)


# --- Runnable PRACH conformance cases ----------------------------------------

RUNNABLE_CASES = [
    # Baseline
    {
        "name": "prach_baseline",
        "dimension": "baseline",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 (Format B4, idx=159, root=1, ZCZ=0, 1 SSB/RO)",
        "description": "Baseline n78 20 MHz 30 kHz TDD: short PRACH Format B4 (idx=159), root=1, ZCZ=0, RAR win=20",
        "cell_cfg": _cell(_BASE_N78),
    },
    # Long PRACH Formats (L_RA = 839, TS 38.211 §6.3.3.1 & Tables 6.3.3.2-2/3)
    {
        "name": "prach_fdd_fmt0_idx16",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=16 (Format 0, 1.25 kHz, L_RA=839, x=1 sf=1)",
        "description": "n3 15 kHz FDD long PRACH Format 0 (1.25 kHz, 1 ms, idx=16)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 16}}),
    },
    {
        "name": "prach_fdd_fmt0_idx27",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=27 (Format 0, 1.25 kHz, every subframe 0..9)",
        "description": "n3 15 kHz FDD long PRACH Format 0 dense (every subframe, idx=27)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 27}}),
    },
    {
        "name": "prach_fdd_fmt1_idx38",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=38 (Format 1, 1.25 kHz, 2-rep, 3 ms)",
        "description": "n3 15 kHz FDD long PRACH Format 1 (1.25 kHz, 2 repetitions, idx=38)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 38}}),
    },
    {
        "name": "prach_fdd_fmt2_idx55",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=55 (Format 2, 1.25 kHz, 4-rep, 3.5 ms)",
        "description": "n3 15 kHz FDD long PRACH Format 2 (1.25 kHz, 4 repetitions, idx=55)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 55}}),
    },
    {
        "name": "prach_fdd_fmt3_idx72",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=72 (Format 3, 5 kHz, 4-rep, L_RA=839)",
        "description": "n3 15 kHz FDD long PRACH Format 3 (5 kHz SCS, 4 repetitions, idx=72)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 72}}),
    },
    {
        "name": "prach_tdd_fmt0_idx4",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=4 (Format 0 on 30 kHz TDD, 1.25 kHz, L_RA=839)",
        "description": "n78 30 kHz TDD long PRACH Format 0 (1.25 kHz, idx=4 in UL subframe 9)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 4}}),
    },
    {
        "name": "prach_tdd_fmt1_ulheavy",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=31 (Format 1 on 30 kHz UL-heavy TDD)",
        "description": "n78 30 kHz UL-heavy TDD long PRACH Format 1 (1.25 kHz, 2-rep, idx=31)",
        "cell_cfg": _cell(_BASE_N78, {"tdd_ul_dl_cfg": _TDD_UL_9SLOTS, "prach": {"prach_config_index": 31}}),
    },
    {
        "name": "prach_tdd_fmt2_ulheavy",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=36 (Format 2 on 30 kHz UL-heavy TDD)",
        "description": "n78 30 kHz UL-heavy TDD long PRACH Format 2 (1.25 kHz, 4-rep, idx=36)",
        "cell_cfg": _cell(_BASE_N78, {"tdd_ul_dl_cfg": _TDD_UL_9SLOTS, "prach": {"prach_config_index": 36}}),
    },
    {
        "name": "prach_tdd_fmt3_idx44",
        "dimension": "long_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=44 (Format 3 on 30 kHz TDD, 5 kHz, L_RA=839)",
        "description": "n78 30 kHz TDD long PRACH Format 3 (5 kHz SCS, 4 repetitions, idx=44 in UL subframe 9)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 44}}),
    },
    # Short PRACH Formats (L_RA = 139, TS 38.211 Tables 6.3.3.2-2/3)
    {
        "name": "prach_tdd_fmtA1_idx77",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=77 (Format A1, 2 sym, S=0, 6 RO/slot)",
        "description": "n78 30 kHz TDD short PRACH Format A1 (idx=77, starting sym 0, 6 occasions/slot)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 77}}),
    },
    {
        "name": "prach_tdd_fmtA1_idx81",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=81 (Format A1, 2 sym, S=7, 3 RO/slot)",
        "description": "n78 30 kHz TDD short PRACH Format A1 (idx=81, non-zero starting sym 7, 3 RO/slot)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 81}}),
    },
    {
        "name": "prach_tdd_fmtA3_idx122",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=122 (Format A3, 6 sym, S=0, 2 RO/slot)",
        "description": "n78 30 kHz TDD short PRACH Format A3 (idx=122, starting sym 0, 2 occasions/slot)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 122}}),
    },
    {
        "name": "prach_tdd_fmtA3_idx123",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=123 (Format A3, 6 sym, S=7, 1 RO/slot, sf=9)",
        "description": "n78 30 kHz TDD short PRACH Format A3 (idx=123, non-zero starting sym 7, 1 RO/slot)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 123}}),
    },
    {
        "name": "prach_tdd_fmtB4_idx145",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=145 (Format B4, x=16 / 160 ms period, S=0, 2 slots/sf)",
        "description": "n78 30 kHz TDD short PRACH Format B4 sparse 160 ms period (idx=145, S=0)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 145}}),
    },
    {
        "name": "prach_tdd_fmtB4_idx160",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=160 (Format B4, x=1 / 10 ms period, S=2)",
        "description": "n78 30 kHz TDD short PRACH Format B4 (idx=160, starting sym 2, 10 ms period)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 160}}),
    },
    {
        "name": "prach_tdd_fmtC0_idx172",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=172 (Format C0, 1+1 sym, S=2, 6 RO/slot)",
        "description": "n78 30 kHz TDD short PRACH Format C0 (idx=172, single-symbol ZC + GP, 6 RO/slot)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 172}}),
    },
    {
        "name": "prach_tdd_fmtC2_idx196",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-3 idx=196 (Format C2, 4+2 sym, S=2, 2 RO/slot)",
        "description": "n78 30 kHz TDD short PRACH Format C2 (idx=196, 4-symbol ZC + 2-sym GP, 2 RO/slot)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_config_index": 196}}),
    },
    {
        "name": "prach_fdd_fmtA1_idx99",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=99 (Format A1 on 15 kHz FDD, 6 RO/slot)",
        "description": "n3 15 kHz FDD short PRACH Format A1 (15 kHz PRACH SCS, idx=99)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 99}}),
    },
    {
        "name": "prach_fdd_fmtA3_idx156",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=156 (Format A3 on 15 kHz FDD, 2 RO/slot)",
        "description": "n3 15 kHz FDD short PRACH Format A3 (15 kHz PRACH SCS, idx=156)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 156}}),
    },
    {
        "name": "prach_fdd_fmtB4_idx210",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=210 (Format B4 on 15 kHz FDD, 12 sym)",
        "description": "n3 15 kHz FDD short PRACH Format B4 (15 kHz PRACH SCS, idx=210)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 210}}),
    },
    {
        "name": "prach_fdd_fmtC0_idx227",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=227 (Format C0 on 15 kHz FDD, 7 RO/slot)",
        "description": "n3 15 kHz FDD short PRACH Format C0 (15 kHz PRACH SCS, idx=227)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 227}}),
    },
    {
        "name": "prach_fdd_fmtC2_idx247",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-2 idx=247 (Format C2 on 15 kHz FDD, 2 RO/slot)",
        "description": "n3 15 kHz FDD short PRACH Format C2 (15 kHz PRACH SCS, idx=247)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 247}}),
    },
    # Root sequence index (TS 38.211 §6.3.3.1 Tables 6.3.3.1-3/4)
    {
        "name": "prach_short_root_0",
        "dimension": "root_sequence",
        "spec_ref": "TS 38.211 Table 6.3.3.1-4 (L_RA=139 prach-RootSequenceIndex=0)",
        "description": "Short PRACH B4 with minimum root sequence index 0",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_root_sequence_index": 0}}),
    },
    {
        "name": "prach_short_root_137",
        "dimension": "root_sequence",
        "spec_ref": "TS 38.211 Table 6.3.3.1-4 (L_RA=139 prach-RootSequenceIndex=137 wrap-around)",
        "description": "Short PRACH B4 with maximum root sequence index 137 (wraps across 137 -> 0)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_root_sequence_index": 137}}),
    },
    {
        "name": "prach_long_root_0",
        "dimension": "root_sequence",
        "spec_ref": "TS 38.211 Table 6.3.3.1-3 (L_RA=839 prach-RootSequenceIndex=0)",
        "description": "Long PRACH Format 0 (FDD) with minimum root sequence index 0",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 16, "prach_root_sequence_index": 0}}),
    },
    {
        "name": "prach_long_root_837",
        "dimension": "root_sequence",
        "spec_ref": "TS 38.211 Table 6.3.3.1-3 (L_RA=839 prach-RootSequenceIndex=837 wrap-around)",
        "description": "Long PRACH Format 0 (FDD) with maximum root sequence index 837 (wraps across 837 -> 0)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 16, "prach_root_sequence_index": 837}}),
    },
    # Zero Correlation Zone (N_CS, TS 38.211 Tables 6.3.3.1-5/7)
    {
        "name": "prach_short_zcz_5",
        "dimension": "zero_corr_zone",
        "spec_ref": "TS 38.211 Table 6.3.3.1-7 (L_RA=139 ZCZ=5, N_CS=8, 17 shifts/root)",
        "description": "Short PRACH B4 with zeroCorrelationZoneConfig=5 (cyclic shifts within root)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"zero_correlation_zone": 5}}),
    },
    {
        "name": "prach_short_zcz_10",
        "dimension": "zero_corr_zone",
        "spec_ref": "TS 38.211 Table 6.3.3.1-7 (L_RA=139 ZCZ=10, N_CS=23, 6 shifts/root)",
        "description": "Short PRACH B4 with zeroCorrelationZoneConfig=10 (N_CS=23)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"zero_correlation_zone": 10}}),
    },
    {
        "name": "prach_short_zcz_15",
        "dimension": "zero_corr_zone",
        "spec_ref": "TS 38.211 Table 6.3.3.1-7 (L_RA=139 ZCZ=15, N_CS=69, 2 shifts/root)",
        "description": "Short PRACH B4 with maximum zeroCorrelationZoneConfig=15 (N_CS=69)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"zero_correlation_zone": 15}}),
    },
    {
        "name": "prach_long_zcz_5",
        "dimension": "zero_corr_zone",
        "spec_ref": "TS 38.211 Table 6.3.3.1-5 (L_RA=839 Format 0 ZCZ=5, N_CS=26)",
        "description": "Long PRACH Format 0 (FDD) with zeroCorrelationZoneConfig=5 (N_CS=26)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 16, "zero_correlation_zone": 5}}),
    },
    {
        "name": "prach_long_zcz_13",
        "dimension": "zero_corr_zone",
        "spec_ref": "TS 38.211 Table 6.3.3.1-5 (L_RA=839 Format 0 ZCZ=13, N_CS=167)",
        "description": "Long PRACH Format 0 (FDD) with high zeroCorrelationZoneConfig=13 (N_CS=167)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 16, "zero_correlation_zone": 13}}),
    },
    # Frequency start & guardbands (TS 38.211 §6.3.3.2)
    {
        "name": "prach_freq_start_20",
        "dimension": "freq_domain",
        "spec_ref": "TS 38.211 §6.3.3.2 (msg1-FrequencyStart=20, mid-BWP PRACH placement)",
        "description": "PRACH placed at mid-BWP prach_frequency_start=20",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_frequency_start": 20}}),
    },
    {
        "name": "prach_freq_start_24",
        "dimension": "freq_domain",
        "spec_ref": "TS 38.211 §6.3.3.2 (msg1-FrequencyStart=24, upper-BWP PRACH inside PUCCH gap)",
        "description": "PRACH placed at upper-BWP prach_frequency_start=24 (adjacent to upper PUCCH guardband)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"prach_frequency_start": 24}}),
    },
    {
        "name": "prach_guardband_4",
        "dimension": "freq_domain",
        "spec_ref": "TS 38.211 §6.3.3.2 (4-RB PRACH guardband on each side of RO)",
        "description": "Expanded 4-RB guardband on each side of PRACH occasion (nof_prach_guardbands_rbs=4)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"nof_prach_guardbands_rbs": 4}}),
    },
    # SSB-to-RO mapping, preamble partitioning & CFRA (TS 38.213 §8.1)
    {
        "name": "prach_ssb_per_ro_half",
        "dimension": "ssb_and_preambles",
        "spec_ref": "TS 38.213 §8.1 (ssb-perRACH-Occasion = oneHalf, 2 ROs per SSB)",
        "description": "SSB-to-RO mapping nof_ssb_per_ro=1/2 (2 RACH occasions per SSB)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"nof_ssb_per_ro": "1/2"}}),
    },
    {
        "name": "prach_ssb_per_ro_eighth",
        "dimension": "ssb_and_preambles",
        "spec_ref": "TS 38.213 §8.1 (ssb-perRACH-Occasion = oneEighth, 8 ROs per SSB)",
        "description": "SSB-to-RO mapping nof_ssb_per_ro=1/8 (8 RACH occasions per SSB)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"nof_ssb_per_ro": "1/8"}}),
    },
    {
        "name": "prach_preambles_16",
        "dimension": "ssb_and_preambles",
        "spec_ref": "TS 38.331 RACH-ConfigCommon (totalNumberOfRA-Preambles=16, CB=16)",
        "description": "Reduced RA preamble pool: total_nof_ra_preambles=16, nof_cb_preambles_per_ssb=16",
        "cell_cfg": _cell(_BASE_N78, {
            "prach": {"total_nof_ra_preambles": 16, "nof_cb_preambles_per_ssb": 16},
        }),
    },
    {
        "name": "prach_cfra_32cb_64tot",
        "dimension": "ssb_and_preambles",
        "spec_ref": "TS 38.331 RACH-ConfigCommon (32 CB + 32 CFRA preamble split)",
        "description": "CBRA/CFRA preamble split: 32 CB preambles out of 64 total with cfra_enabled=true",
        "cell_cfg": _cell(_BASE_N78, {
            "prach": {"total_nof_ra_preambles": 64, "nof_cb_preambles_per_ssb": 32, "cfra_enabled": True},
        }),
    },
    # RAR window, Msg3 MCS, power control, ramping & backoff indicator
    {
        "name": "prach_rar_win_8_fdd",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.321 §5.1.4 (tight ra-ResponseWindow = sl8 / 8 ms on 15 kHz FDD)",
        "description": "Tight RA-ResponseWindow ra_resp_window=8 slots (8 ms on n3 15 kHz FDD, tighter than default 10)",
        "cell_cfg": _cell(_BASE_N3, {"prach": {"prach_config_index": 16, "ra_resp_window": 8}}),
    },
    {
        "name": "prach_msg3_mcs_5",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.213 §8.3 (RAR UL grant Msg3 fixed MCS=5, QPSK high rate)",
        "description": "Msg3 scheduled with fixed_msg3_mcs=5 (QPSK higher code rate)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"fixed_msg3_mcs": 5}}),
    },
    {
        "name": "prach_msg3_mcs_10",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.213 §8.3 (RAR UL grant Msg3 fixed MCS=10, 16QAM)",
        "description": "Msg3 scheduled with fixed_msg3_mcs=10 (16QAM modulation in RAR UL grant)",
        "cell_cfg": _cell(_BASE_N78, {"prach": {"fixed_msg3_mcs": 10}}),
    },
    {
        "name": "prach_pw_neg110_ramp6",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.213 §7.4 (preambleReceivedTargetPower=-110 dBm, powerRampingStep=6 dB)",
        "description": "PRACH open-loop power target -110 dBm, 6 dB ramping step, preamble_trans_max=20",
        "cell_cfg": _cell(_BASE_N78, {
            "prach": {"preamble_rx_target_pw": -110, "power_ramping_step_db": 6, "preamble_trans_max": 20},
        }),
    },
    {
        "name": "prach_pw_neg80_ramp0",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.213 §7.4 (preambleReceivedTargetPower=-80 dBm, powerRampingStep=0 dB, max=3)",
        "description": "PRACH open-loop power target -80 dBm, 0 dB ramping step, preamble_trans_max=3",
        "cell_cfg": _cell(_BASE_N78, {
            "prach": {"preamble_rx_target_pw": -80, "power_ramping_step_db": 0, "preamble_trans_max": 3},
        }),
    },
    {
        "name": "prach_backoff_ind_20ms",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.321 §5.1.4 Table 7.2-1 (RAR Backoff Indicator = 20 ms configured)",
        "description": "RAR Backoff Indicator configured (duration=20 ms, max_preambles=8)",
        "cell_cfg": _cell(_BASE_N78, {
            "prach": {"backoff_indicator_duration_ms": 20, "backoff_indicator_max_preambles": 8},
        }),
    },
    # Rel-16 2-Step RACH (MsgA/MsgB, TS 38.321 §5.1.1 / TS 38.213 §8.1A)
    {
        "name": "prach_two_step_tdd_b4",
        "dimension": "two_step_rach",
        "spec_ref": "TS 38.213 §8.1A / TS 38.331 RACH-ConfigCommonTwoStepRA-r16 (TDD Format B4)",
        "description": "Rel-16 2-step RACH (MsgA/MsgB) broadcast in SIB1 on n78 TDD Format B4 (RSRP thres -120 dBm)",
        "cell_cfg": _cell(_BASE_N78, {
            "prach": {
                "nof_cb_preambles_per_ssb": 48,
                "two_step": {
                    "cb_preambles_per_ssb_per_shared_ro": 16,
                    "msgA_rsrp_thres_dbm": -120,
                    "msgB_response_window_slots": 40,
                    "td_offset": 9,
                    "pusch_td_res_index": 0,
                    "mcs": 0,
                    "nof_prbs_per_msgA_po": 4,
                    "prb_start": 20,
                    "po_fdm": 1,
                },
            },
        }),
    },
    {
        "name": "prach_two_step_fdd_fmt0",
        "dimension": "two_step_rach",
        "spec_ref": "TS 38.213 §8.1A / TS 38.331 RACH-ConfigCommonTwoStepRA-r16 (FDD Format 0)",
        "description": "Rel-16 2-step RACH (MsgA/MsgB) broadcast in SIB1 on n3 FDD Format 0",
        "cell_cfg": _cell(_BASE_N3, {
            "prach": {
                "prach_config_index": 16,
                "nof_cb_preambles_per_ssb": 48,
                "two_step": {
                    "cb_preambles_per_ssb_per_shared_ro": 16,
                    "msgA_rsrp_thres_dbm": -120,
                    "msgB_response_window_slots": 20,
                    "td_offset": 6,
                    "pusch_td_res_index": 0,
                    "mcs": 0,
                    "nof_prbs_per_msgA_po": 4,
                    "prb_start": 20,
                    "po_fdm": 1,
                },
            },
        }),
    },
]


# --- 3GPP PRACH cases OCUDU itself cannot run --------------------------------

OCUDU_UNSUPPORTED = [
    {
        "name": "prach_format_a2",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Tables 6.3.3.2-2/3 (PRACH Format A2, 4 symbols)",
        "ocudu_ref": "lib/ran/prach/prach_helper.cpp:20-22",
        "reason": "OCUDU prach_config_index_is_valid() explicitly excludes FR1 FDD [108..146] and FR1 TDD [87..109], rejecting all Format A2 indices.",
    },
    {
        "name": "prach_format_b1",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Tables 6.3.3.2-2/3 (PRACH Format B1, 2 symbols with extended GP)",
        "ocudu_ref": "lib/ran/prach/prach_configuration.cpp:190-210,410-421",
        "reason": "OCUDU marks every Format B1 table entry as PRACH_CONFIG_RESERVED (invalid) and excludes them in prach_helper.cpp:20-22.",
    },
    {
        "name": "prach_mixed_formats_a1b1_a2b2_a3b3",
        "dimension": "short_formats",
        "spec_ref": "TS 38.211 Tables 6.3.3.2-2/3 (mixed PRACH Formats A1/B1, A2/B2, A3/B3)",
        "ocudu_ref": "lib/ran/prach/prach_configuration.cpp:121-129,150-159,180-189,488-532",
        "reason": "OCUDU marks all A1/B1, A2/B2, and A3/B3 entries as PRACH_CONFIG_RESERVED (invalid).",
    },
    {
        "name": "prach_fr2_non_b4_formats",
        "dimension": "fr2_formats",
        "spec_ref": "TS 38.211 Table 6.3.3.2-4 (FR2 Formats A1, A2, A3, B1, C2, A1/B1, A2/B2, A3/B3)",
        "ocudu_ref": "lib/ran/prach/prach_helper.cpp:24",
        "reason": "OCUDU restricts FR2 PRACH configuration indices to [112..143] only, rejecting FR2 Formats A1, A2, A3, B1, C2, and mixed formats.",
    },
    {
        "name": "prach_restricted_sets_type_a_and_b",
        "dimension": "restricted_sets",
        "spec_ref": "TS 38.211 §6.3.3.1 (restrictedSetConfig = restrictedSetTypeA / restrictedSetTypeB)",
        "ocudu_ref": "lib/scheduler/config/ran_cell_config_helper.cpp:231",
        "reason": "OCUDU hardcodes restricted_set = UNRESTRICTED and does not expose restrictedSetTypeA or restrictedSetTypeB for high-speed cells.",
    },
    {
        "name": "prach_msg1_fdm_gt_1",
        "dimension": "freq_domain",
        "spec_ref": "TS 38.213 §8.1 (msg1-FDM in {2, 4, 8} frequency-multiplexed RACH occasions)",
        "ocudu_ref": "lib/scheduler/config/ran_cell_config_helper.cpp:238",
        "reason": "OCUDU hardcodes msg1_fdm = 1 and exposes no YAML option for msg1-FDM = 2, 4, or 8.",
    },
    {
        "name": "prach_ssb_per_ro_gt_1",
        "dimension": "ssb_and_preambles",
        "spec_ref": "TS 38.213 §8.1 (ssb-perRACH-Occasion in {2, 4, 8, 16} multiple SSBs per RO)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1864-1879",
        "reason": "OCUDU CLI11 only allows nof_ssb_per_ro in {1/8, 1/4, 1/2, 1}; sharing one RACH occasion across 2, 4, 8, or 16 SSBs is not configurable.",
    },
    {
        "name": "prach_special_slot_tdd",
        "dimension": "tdd_timing",
        "spec_ref": "TS 38.213 §8.1 (short PRACH occasions inside TDD flexible/special slot UL symbols)",
        "ocudu_ref": "lib/ran/prach/prach_helper.cpp:91-92",
        "reason": "OCUDU requires every PRACH slot to be a full UL slot (is_tdd_full_ul_slot) and explicitly disallows PRACH in TDD special slots.",
    },
    {
        "name": "prach_independent_msg1_scs",
        "dimension": "subcarrier_spacing",
        "spec_ref": "TS 38.331 RACH-ConfigCommon (msg1-SubcarrierSpacing != initial UL BWP SCS)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_translators.cpp:947",
        "reason": "OCUDU derives short-PRACH msg1_scs directly from base_cell.common_scs; independent PRACH SCS (e.g. 15 kHz PRACH in 30 kHz UL BWP) is not configurable.",
    },
    {
        "name": "prach_detector_uncalibrated_zcz",
        "dimension": "zero_corr_zone",
        "spec_ref": "TS 38.211 Tables 6.3.3.1-5/7 (all valid ZCZ 0..15 for 1-port PRACH detector)",
        "ocudu_ref": "lib/phy/upper/channel_processors/prach/prach_detector_phy_validator_impl.cpp:35",
        "reason": "OCUDU's PRACH PHY detector validator rejects specific valid 3GPP 1-port (format, ZCZ) pairs such as Format B4 ZCZ=1,2 and Format 0 ZCZ=15.",
    },
    {
        "name": "prach_rar_window_gt_10ms_nru",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.331 RACH-ConfigGeneric (ra-ResponseWindow > 10 ms, e.g. sl40/sl80 for NR-U)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:2297-2302",
        "reason": "OCUDU enforces ra_resp_window <= 10 ms in licensed bands, rejecting sl40/sl80 at 30 kHz SCS.",
    },
    {
        "name": "prach_group_b_and_con_res_timer_knobs",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.331 RACH-ConfigCommon (groupBconfigured, rsrp-ThresholdSSB, ra-ContentionResolutionTimer)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1764-1910",
        "reason": "OCUDU does not expose YAML knobs for Msg3 Group B preamble partitioning, rsrp-ThresholdSSB, or custom ra-ContentionResolutionTimer values.",
    },
    {
        "name": "prach_rar_window_lt_pipeline_delay",
        "dimension": "ra_procedure",
        "spec_ref": "TS 38.321 §5.1.4 (ultra-short ra-ResponseWindow = sl1, sl2, sl4, sl8, sl10 at 30 kHz TDD)",
        "ocudu_ref": "lib/scheduler/common_scheduling/ra_scheduler.cpp (ZMQ pipeline latency ~7 slots)",
        "reason": "In OCUDU ZMQ mode at 30 kHz TDD (7D1S2U), PRACH arrives at the scheduler ~7 slots later (slot_tx=145.6 for prach_slot=144.19), leaving no valid RAR+Msg3 slot inside ra_resp_window <= 10.",
    },
    {
        "name": "prach_two_step_time_mux_occasions",
        "dimension": "two_step_rach",
        "spec_ref": "TS 38.213 §8.1A (2-step RACH MsgA with multiple time-multiplexed ROs per slot)",
        "ocudu_ref": "lib/du/du_cell_config_validation.cpp:759",
        "reason": "OCUDU explicitly rejects 2-step RACH whenever prach_cfg.nof_occasions_within_slot > 1.",
    },
]


def build_plan(case):
    """Derive sample rate, PRB count and antenna counts for a PRACH conformance case."""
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


def run_prach_case(case, out_dir, duration, core=False, payload_duration=3.0,
                   container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "state": "SKIP", "reason": plan["error"],
            "checks": {}, "milestones": {}, "derived": None, "cell": None, "exit_codes": [],
        }
    row = {"name": case["name"], "files": ["prach_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    return phy_checks.apply(res, case, out_dir, "prach")


def report(verdicts, out_dir):
    lines = [
        "# PRACH Conformance Suite Report",
        "",
        "## Runnable PRACH Test Cases",
        "",
        "| case | dimension | cell | state | detail |",
        "|---|---|---|---|---|",
    ]
    for item in verdicts:
        run = item.get("run") or {}
        cell_str = (f"n{run['band']} {run['bandwidth_mhz']}M/{run['scs_khz']}k "
                    f"{run['antennas']}") if run.get("band") else "-"
        detail = (payload.format_summary(item.get("payload"))
                  if item["state"] == "PASS" and item.get("payload")
                  else (item.get("reason") or "-"))
        lines.append(
            f"| `{item['case']}` | `{item.get('dimension', '-')}` | {cell_str} | "
            f"**{item['state']}** | {detail.splitlines()[0][:150]} |"
        )

    summary = {}
    for item in verdicts:
        summary[item["state"]] = summary.get(item["state"], 0) + 1
    totals = "Totals: " + ", ".join(f"{k} {v}" for k, v in sorted(summary.items()))

    lines += [
        "",
        totals,
        "",
        f"## 3GPP PRACH Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "prach_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:32s} {matrix._detail(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported PRACH cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated PRACH case names")
    parser.add_argument("--dimension", default="", help="filter by PRACH dimension")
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
                        help="list all runnable and OCUDU-unsupported PRACH cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable PRACH Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:32s} [{case['dimension']:17s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP PRACH Cases ({len(OCUDU_UNSUPPORTED)}) ===")
        for idx, u in enumerate(OCUDU_UNSUPPORTED, 1):
            print(f"{idx:2d}. {u['name']:40s} [{u['dimension']:18s}] {u['reason']}")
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
        print("no PRACH case selected", file=sys.stderr)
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
            item = run_prach_case(case, out_dir, opts.duration, core=opts.core,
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
