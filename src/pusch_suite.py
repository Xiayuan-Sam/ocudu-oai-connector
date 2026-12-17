#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP PUSCH conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP PUSCH dimension supported by the pinned OCUDU snapshot
(transform precoding / DFT-s-OFDM, CP-OFDM MCS tables qam64/qam256/qam64lowse,
DMRS additional positions 0..3 & pos3, FDRA Type 1 RB windows & PUCCH distance,
TDRA min_k2, SRS-shortened PUSCH, Rel-16 forced repetitions, UL-heavy TDD,
UCI-on-PUSCH beta offsets, HARQ RV sequences, 2T2R UL MIMO, Configured Grants
Type 1 & Type 2, power control, 7.5 kHz UL shift, and UL DC offset), and
records 3GPP PUSCH features that OCUDU cannot run.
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
OUT = ROOT.parent / "results/pusch"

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


def _cell(base, *overrides):
    return derive.merge(base, *overrides)


# --- Runnable PUSCH conformance cases ----------------------------------------

RUNNABLE_CASES = [
    # Baseline
    {
        "name": "pusch_baseline",
        "dimension": "baseline",
        "spec_ref": "TS 38.214 §6.1 (CP-OFDM, FDRA Type 1, qam64, dmrs_add_pos=2, min_k2=4)",
        "description": "Baseline n78 20 MHz 30 kHz: CP-OFDM PUSCH, Type 1 RIV, qam64, dmrs_add_pos=2, min_k2=4",
        "cell_cfg": _cell(_BASE_N78),
    },
    # Transform Precoding (DFT-s-OFDM, TS 38.211 §6.3.1.4 & §6.4.1.1)
    {
        "name": "pusch_tp_n78_qam64",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.3.1.4 / TS 38.214 Table 6.1.4.1-1 (DFT-s-OFDM qam64 + pi/2-BPSK)",
        "description": "n78 30 kHz TDD transform precoding enabled with qam64 MCS table (Msg3 + dedicated)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"enable_transform_precoding": True, "mcs_table": "qam64"}}),
    },
    {
        "name": "pusch_tp_n78_qam256",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.3.1.4 / TS 38.214 Table 5.1.3.1-2 (DFT-s-OFDM qam256)",
        "description": "n78 30 kHz TDD transform precoding enabled with qam256 MCS table",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"enable_transform_precoding": True, "mcs_table": "qam256"}}),
    },
    {
        "name": "pusch_tp_n78_qam64lowse",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.3.1.4 / TS 38.214 Table 6.1.4.1-2 (DFT-s-OFDM qam64LowSE)",
        "description": "n78 30 kHz TDD transform precoding enabled with qam64lowse MCS table",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"enable_transform_precoding": True, "mcs_table": "qam64lowse"}}),
    },
    {
        "name": "pusch_tp_n78_dmrs_pos0",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.4.1.1.1.2 (DFT-s-OFDM low-PAPR DMRS, add_pos=0)",
        "description": "Transform precoding with PUSCH DMRS additional position 0 (front-loaded only)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"enable_transform_precoding": True, "dmrs_additional_position": 0}}),
    },
    {
        "name": "pusch_tp_n78_dmrs_pos1",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.4.1.1.1.2 (DFT-s-OFDM low-PAPR DMRS, add_pos=1)",
        "description": "Transform precoding with PUSCH DMRS additional position 1",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"enable_transform_precoding": True, "dmrs_additional_position": 1}}),
    },
    {
        "name": "pusch_tp_n78_dmrs_pos3",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.4.1.1.1.2 (DFT-s-OFDM low-PAPR DMRS, add_pos=3)",
        "description": "Transform precoding with PUSCH DMRS additional position 3 (4 DMRS symbols/slot)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"enable_transform_precoding": True, "dmrs_additional_position": 3}}),
    },
    {
        "name": "pusch_tp_n78_rb_4_12",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.3.1.4 (DFT-s-OFDM 2^a*3^b*5^c PRB bounds [4..12])",
        "description": "Transform precoding with bounded PRB allocation [4..12] RBs",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {
            "enable_transform_precoding": True, "min_rb_size": 4, "max_rb_size": 12,
        }}),
    },
    {
        "name": "pusch_tp_n3_15k_fdd",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.211 §6.3.1.4 (15 kHz FDD DFT-s-OFDM)",
        "description": "n3 15 kHz FDD with transform precoding enabled",
        "cell_cfg": _cell(_BASE_N3, {"pusch": {"enable_transform_precoding": True}}),
    },
    # MCS Tables & Modulation Orders (CP-OFDM, TS 38.214 §6.1.4.1)
    {
        "name": "pusch_mcs_qam64_qpsk",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-1 (qam64 forced QPSK MCS 0..9)",
        "description": "CP-OFDM 64QAM MCS table clamped to QPSK range [0..9]",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"mcs_table": "qam64", "min_ue_mcs": 0, "max_ue_mcs": 9}}),
    },
    {
        "name": "pusch_mcs_qam64_16qam",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-1 (qam64 forced 16QAM MCS 10..16)",
        "description": "CP-OFDM 64QAM MCS table clamped to 16QAM range [10..16]",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"mcs_table": "qam64", "min_ue_mcs": 10, "max_ue_mcs": 16}}),
    },
    {
        "name": "pusch_mcs_qam64_64qam_max28",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-1 (qam64 forced 64QAM up to MCS 28)",
        "description": "CP-OFDM 64QAM MCS table clamped to 64QAM range [17..28]",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"mcs_table": "qam64", "min_ue_mcs": 17, "max_ue_mcs": 28}}),
    },
    {
        "name": "pusch_mcs_qam256_high",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-2 (qam256 forced 256QAM MCS 20..27)",
        "description": "CP-OFDM 256QAM MCS table forced into 256QAM range [20..27]",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"mcs_table": "qam256", "min_ue_mcs": 20, "max_ue_mcs": 27}}),
    },
    {
        "name": "pusch_mcs_qam64lowse",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-3 (qam64LowSE URLLC MCS table)",
        "description": "CP-OFDM 64QAM Low-SE MCS table [0..15]",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"mcs_table": "qam64lowse", "min_ue_mcs": 0, "max_ue_mcs": 15}}),
    },
    # PUSCH DMRS (CP-OFDM, TS 38.211 §6.4.1.1)
    {
        "name": "pusch_dmrs_add_pos_0",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 6.4.1.1.3-3 (dmrs-AdditionalPosition=pos0)",
        "description": "PUSCH DMRS additional position 0 (front-loaded symbol only)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"dmrs_additional_position": 0}}),
    },
    {
        "name": "pusch_dmrs_add_pos_1",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 6.4.1.1.3-3 (dmrs-AdditionalPosition=pos1)",
        "description": "PUSCH DMRS additional position 1 (2 DMRS symbols per slot)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"dmrs_additional_position": 1}}),
    },
    {
        "name": "pusch_dmrs_add_pos_3",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 6.4.1.1.3-3 (dmrs-AdditionalPosition=pos3, 4 DMRS sym/slot)",
        "description": "PUSCH DMRS additional position 3 (max 4 DMRS symbols per slot)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"dmrs_additional_position": 3}}),
    },
    {
        "name": "pusch_dmrs_pos3_add_pos_1",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 6.4.1.1.3-3 (MIB dmrs-TypeA-Position=pos3 + add_pos=1)",
        "description": "MIB dmrs-TypeA-Position=pos3 (via coreset0_index=5) combined with PUSCH add_pos=1",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"common": {"coreset0_index": 5}},
            "pusch": {"dmrs_additional_position": 1},
        }),
    },
    # FDRA & RB Windows (Type 1 RIV)
    {
        "name": "pusch_fdra_narrow_1_4rb",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §6.1.2.2.2 (narrow 1..4 RB PUSCH grants)",
        "description": "Narrow PUSCH allocation capped to [1..4] RBs (small TBS / BG2)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"min_rb_size": 1, "max_rb_size": 4}}),
    },
    {
        "name": "pusch_fdra_bounded_10_20rb",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §6.1.2.2.2 (bounded 10..20 RB PUSCH grants)",
        "description": "Bounded PUSCH allocation size [10..20] RBs",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"min_rb_size": 10, "max_rb_size": 20}}),
    },
    {
        "name": "pusch_fdra_upper_20_45",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §6.1.2.2.2 (Type 1 RIV upper-band RB window [20..45))",
        "description": "Upper-band PUSCH RB window [20..45) exercising non-zero RB_start",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"start_rb": 20, "end_rb": 45}}),
    },
    {
        "name": "pusch_fdra_mid_8_30",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §6.1.2.2.2 (Type 1 RIV mid-band RB window [8..30))",
        "description": "Mid-band PUSCH RB window [8..30)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"start_rb": 8, "end_rb": 30}}),
    },
    {
        "name": "pusch_fdra_pucch_dist_4",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §6.1.2.2 (min_pucch_pusch_prb_distance=4)",
        "description": "4-PRB guard distance enforced between PUCCH and UE-dedicated PUSCH",
        "cell_cfg": _cell(_BASE_N78, {"ul_common": {"min_pucch_pusch_prb_distance": 4}}),
    },
    # TDRA (min_k2, SRS-shortened PUSCH, Rel-16 repetitions, UL-heavy TDD)
    {
        "name": "pusch_tdra_min_k2_1",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 (tightest scheduling delay min_k2=1)",
        "description": "n78 30 kHz TDD with minimum UL scheduling offset min_k2=1",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"min_k2": 1}}),
    },
    {
        "name": "pusch_tdra_min_k2_2",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 (min_k2=2 on 30 kHz TDD)",
        "description": "n78 30 kHz TDD with minimum UL scheduling offset min_k2=2",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"min_k2": 2}}),
    },
    {
        "name": "pusch_tdra_min_k2_2_15k_fdd",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 (min_k2=2 on 15 kHz FDD)",
        "description": "n3 15 kHz FDD with UL scheduling offset min_k2=2",
        "cell_cfg": _cell(_BASE_N3, {"pusch": {"min_k2": 2}}),
    },
    {
        "name": "pusch_tdra_periodic_srs_short",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 (SRS-shortened PUSCH TDRA L < 14)",
        "description": "Periodic SRS enabled so PUSCH TDRA includes shortened symbol lengths (L < 14)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic"}}),
    },
    {
        "name": "pusch_tdra_rep_2_forced",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 Rel-16 (PUSCH repetition Type A, max_nof_rep=2, forced)",
        "description": "Rel-16 dynamic PUSCH repetitions forced (max_nof_rep=2, force_rep=true)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"max_nof_rep": 2, "force_rep": True}}),
    },
    {
        "name": "pusch_tdra_rep_4_forced",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 Rel-16 (PUSCH repetition Type A, max_nof_rep=4, forced)",
        "description": "Rel-16 dynamic PUSCH repetitions forced (max_nof_rep=4, force_rep=true)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"max_nof_rep": 4, "force_rep": True, "max_nof_harq_retxs": 2}}),
    },
    {
        "name": "pusch_tdra_ul_heavy_tdd",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 (UL-heavy TDD 3D1S6U, multi-k2 per DL slot)",
        "description": "UL-heavy TDD pattern (3D 1S 6U) exercising multiple k2 TDRA entries per DL slot",
        "cell_cfg": _cell(_BASE_N78, {
            "tdd_ul_dl_cfg": {
                "dl_ul_tx_period": 10, "nof_dl_slots": 3, "nof_dl_symbols": 6,
                "nof_ul_slots": 6, "nof_ul_symbols": 4,
            },
        }),
    },
    # UCI-on-PUSCH Beta Offsets (TS 38.212 §6.3.2)
    {
        "name": "pusch_uci_beta_offsets_high",
        "dimension": "uci_on_pusch",
        "spec_ref": "TS 38.212 §6.3.2.4 / TS 38.213 Table 9.3-1/2 (non-default UCI-on-PUSCH beta offsets)",
        "description": "Higher semi-static UCI-on-PUSCH beta offsets (ACK idx 15, CSI P1/P2 idx 12)",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {
            "beta_offset_ack_idx_1": 15, "beta_offset_ack_idx_2": 15, "beta_offset_ack_idx_3": 15,
            "beta_offset_csi_p1_idx_1": 12, "beta_offset_csi_p2_idx_1": 12,
        }}),
    },
    # HARQ RV Sequence & UL MIMO
    {
        "name": "pusch_harq_rv_0_only",
        "dimension": "harq",
        "spec_ref": "TS 38.214 §6.1.2.1 (rv_sequence=[0])",
        "description": "PUSCH RV sequence fixed to [0]",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"rv_sequence": [0]}}),
    },
    {
        "name": "pusch_harq_rv_0321",
        "dimension": "harq",
        "spec_ref": "TS 38.214 §6.1.2.1 (alternate rv_sequence=[0, 3, 2, 1])",
        "description": "PUSCH alternate RV sequence [0, 3, 2, 1]",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"rv_sequence": [0, 3, 2, 1]}}),
    },
    {
        "name": "pusch_mimo_2t2r_ul_rank2",
        "dimension": "mimo",
        "spec_ref": "TS 38.214 §6.1.1.1 (2T2R codebook UL MIMO max_rank=2)",
        "description": "2T2R cell with UL PUSCH max_rank=2",
        "cell_cfg": _cell(_BASE_N78, {"nof_antennas_dl": 2, "nof_antennas_ul": 2, "pusch": {"max_rank": 2}}),
    },
    # Configured Grants (TS 38.214 §6.1.2.3)
    {
        "name": "pusch_cg_type1",
        "dimension": "configured_grant",
        "spec_ref": "TS 38.214 §6.1.2.3 (Configured Grant Type 1, periodicity=10 slots)",
        "description": "Configured Grant Type 1 (RRC-activated periodic PUSCH, 10-slot period, MCS 10)",
        "cell_cfg": _cell(_BASE_N78, {"cg": {"periodicity_slots": 10, "type2": False, "mcs": 10}}),
    },
    {
        "name": "pusch_cg_type2",
        "dimension": "configured_grant",
        "spec_ref": "TS 38.214 §6.1.2.3 (Configured Grant Type 2, CS-RNTI DCI activation)",
        "description": "Configured Grant Type 2 (CS-RNTI DCI-activated periodic PUSCH, 10-slot period, MCS 10)",
        "cell_cfg": _cell(_BASE_N78, {"cg": {"periodicity_slots": 10, "type2": True, "mcs": 10}}),
    },
    # Power Control & UL Carrier/RF Knobs
    {
        "name": "pusch_pw_ctrl_cl_phr_alpha07",
        "dimension": "power_control",
        "spec_ref": "TS 38.213 §7.1.1 (closed-loop TPC, PHR BW adaptation, alpha=0.7, p0=-80)",
        "description": "Closed-loop UL power control, PHR BW adaptation, fractional alpha=0.7, p0=-80 dBm",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {
            "enable_cl_loop_pw_control": True,
            "enable_phr_bw_adaptation": True,
            "pl_compensation_factor": 0.7,
            "p0_nominal_with_grant": -80,
        }}),
    },
    {
        "name": "pusch_ul_freq_shift_7p5khz_n3",
        "dimension": "rf_carrier",
        "spec_ref": "TS 38.211 §6.3.3.2 / TS 38.331 frequencyShift7p5khz=true (FDD LTE/NR coexistence)",
        "description": "n3 15 kHz FDD with UL 7.5 kHz frequency shift enabled",
        "cell_cfg": _cell(_BASE_N3, {"ul_common": {"freq_shift_7p5khz": True}}),
    },
    {
        "name": "pusch_ul_dc_offset_outside",
        "dimension": "rf_carrier",
        "spec_ref": "TS 38.331 txDirectCurrentLocation=outside (UL carrier)",
        "description": "UL carrier DC offset set to outside carrier",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"dc_offset": "outside"}}),
    },
    {
        "name": "pusch_ul_dc_offset_sc12",
        "dimension": "rf_carrier",
        "spec_ref": "TS 38.331 UL txDirectCurrentLocation (+12 subcarriers)",
        "description": "UL carrier DC offset shifted +12 subcarriers from center",
        "cell_cfg": _cell(_BASE_N78, {"pusch": {"dc_offset": "12"}}),
    },
]

# --- 3GPP PUSCH cases that OCUDU cannot run (verified against OCUDU source) --

OCUDU_UNSUPPORTED = [
    {
        "name": "pusch_fdra_type0_and_dynamic_switch",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §6.1.2.2.1 (PUSCH FDRA Type 0 RBG bitmap and dynamicSwitch)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1027-1316, ue_configuration.cpp:176",
        "reason": "OCUDU exposes no resource_allocation/rbg_size knob for PUSCH (always Type 1 RIV).",
    },
    {
        "name": "pusch_frequency_hopping",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §6.3 (intra-slot and inter-slot PUSCH frequency hopping)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1027-1316",
        "reason": "OCUDU exposes frequency hopping for PUCCH only, not for PUSCH.",
    },
    {
        "name": "pusch_mapping_type_b_and_rep_type_b",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §6.1.2.1 (PUSCH Mapping Type B, partial UL slots, Rel-16 Repetition Type B)",
        "ocudu_ref": "lib/scheduler/config/time_domain_resource_helper.cpp:331-335,374",
        "reason": "OCUDU only generates full-slot/SRS-trimmed Mapping Type A starting at symbol 0 (partial UL slots TODO).",
    },
    {
        "name": "pusch_dmrs_config_type2",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 §6.4.1.1 (PUSCH DMRS Configuration Type 2, 6 CDM groups)",
        "ocudu_ref": "lib/scheduler/config/ue_configuration.cpp:203, du_high_config_cli11_schema.cpp:1027-1316",
        "reason": "OCUDU hardcodes pusch_dmrs_A_type = dmrs_config_type::type1 with no YAML option for Type 2.",
    },
    {
        "name": "pusch_dmrs_double_symbol_len2",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 §6.4.1.1 (PUSCH DMRS maxLength=len2 double-symbol DMRS)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1027-1316",
        "reason": "OCUDU exposes no YAML option for double-symbol (len2) PUSCH DMRS.",
    },
    {
        "name": "pusch_custom_scrambling_and_dmrs_hopping",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 §6.3.1.1 / §6.4.1.1 (dataScramblingIdentityPUSCH, scramblingID0/1, nPUSCH-Identity, group/sequenceHopping)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1027-1316",
        "reason": "OCUDU exposes no YAML options for custom PUSCH data/DMRS scrambling IDs or DMRS group/sequence hopping.",
    },
    {
        "name": "pusch_non_codebook_and_coherent_subset",
        "dimension": "mimo",
        "spec_ref": "TS 38.214 §6.1.1 (txConfig=nonCodebook, codebookSubset=fully/partialCoherent)",
        "ocudu_ref": "serving_cell_config_factory.cpp:206, du_high_config_cli11_schema.cpp:1027-1316",
        "reason": "OCUDU defaults to codebook non-coherent TX scheme and exposes no nonCodebook or codebookSubset YAML knob.",
    },
    {
        "name": "pusch_ul_ptrs",
        "dimension": "ptrs",
        "spec_ref": "TS 38.211 §6.4.1.2 (PTRS-UplinkConfig CP-OFDM and DFT-s-OFDM)",
        "ocudu_ref": "lib/scheduler/config/ue_configuration.cpp:174",
        "reason": "OCUDU hardcodes ptrs_uplink_configured = false; UL PT-RS is not exposed in YAML.",
    },
    {
        "name": "pusch_cbg_retransmission",
        "dimension": "harq",
        "spec_ref": "TS 38.214 §6.1.5 (PUSCH-CodeBlockGroupTransmission, CBGTI in DCI 0_1)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1027-1316",
        "reason": "OCUDU does not implement CBG-based PUSCH retransmissions.",
    },
    {
        "name": "pusch_xoverhead_tbs_scaling",
        "dimension": "tbs",
        "spec_ref": "TS 38.214 §6.1.4.2 (PUSCH xOverhead in {xOh6, xOh12, xOh18})",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1027-1316, asn1_rrc_config_helpers.cpp:2683-2692",
        "reason": "While ASN.1 encoding exists, OCUDU exposes no YAML option to configure PUSCH xOverhead.",
    },
    {
        "name": "pusch_dynamic_uci_beta_offsets",
        "dimension": "uci_on_pusch",
        "spec_ref": "TS 38.213 §9.3 (betaOffsets=dynamic, 2-bit beta-offset indicator in DCI 0_1)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1166-1200",
        "reason": "OCUDU only exposes semi-static UCI-on-PUSCH beta-offset indices.",
    },
    {
        "name": "pusch_harq_count_lt16_or_32_mode_b_tn",
        "dimension": "harq",
        "spec_ref": "TS 38.331 (UL nof_harqs < 16; Rel-17 32 UL HARQs & HARQ Mode B on TN bands)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:1060-1066, du_high_config_validator.cpp:508-516",
        "reason": "CLI11 only allows {16, 32} UL HARQs, and validator restricts 32 UL HARQs and HARQ Mode B strictly to NTN bands.",
    },
    {
        "name": "pusch_independent_msg3_vs_dedicated_tp",
        "dimension": "transform_precoding",
        "spec_ref": "TS 38.331 (msg3-transformPrecoder configured independently from dedicated PUSCH transformPrecoder)",
        "ocudu_ref": "du_high_config_translators.cpp:940,1056",
        "reason": "OCUDU couples both msg3_transform_precoder and dedicated transform_precoding_enabled to a single boolean.",
    },
]


def build_plan(case):
    """Turn a runnable PUSCH case definition into a `matrix.run_cell`-compatible plan."""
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


def run_pusch_case(case, out_dir, duration, core=False, payload_duration=3.0,
                   container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "state": "SKIP", "reason": plan["error"],
            "checks": {}, "milestones": {}, "derived": None, "cell": None, "exit_codes": [],
        }
    row = {"name": case["name"], "files": ["pusch_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    return phy_checks.apply(res, case, out_dir, "pusch")


def report(verdicts, out_dir):
    lines = [
        "# PUSCH Conformance Suite Report",
        "",
        "## Runnable PUSCH Test Cases",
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
        f"## 3GPP PUSCH Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "pusch_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:32s} {matrix._detail(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported PUSCH cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated PUSCH case names")
    parser.add_argument("--dimension", default="", help="filter by PUSCH dimension")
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
                        help="list all runnable and OCUDU-unsupported PUSCH cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable PUSCH Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:32s} [{case['dimension']:19s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP PUSCH Cases ({len(OCUDU_UNSUPPORTED)}) ===")
        for idx, u in enumerate(OCUDU_UNSUPPORTED, 1):
            print(f"{idx:2d}. {u['name']:40s} [{u['dimension']:19s}] {u['reason']}")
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
        print("no PUSCH case selected", file=sys.stderr)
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
            item = run_pusch_case(case, out_dir, opts.duration, core=opts.core,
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
