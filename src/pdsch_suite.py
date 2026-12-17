#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP PDSCH conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP PDSCH dimension supported by the pinned OCUDU snapshot
(FDRA Type 0/1/dynamic_switch, RBG config1/2, RB windows, VRB-to-PRB
interleaving L=2/4, MCS tables qam64/qam256/qam64lowse & fixed SIB1/RAR MCS,
DMRS additional positions 0..3 & pos3, TDRA S/L & Rel-16 repetitions, HARQ
process counts & RV sequences, 2T2R/4T4R MIMO rank 1..4, CSI-RS multiplexing,
and DC offset), and records 3GPP PDSCH features that OCUDU cannot run.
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
OUT = ROOT.parent / "results/pdsch"

_BASE_N78 = {
    "dl_arfcn": 632628,
    "band": 78,
    "channel_bandwidth_MHz": 20,
    "common_scs": 30,
    "plmn": "00101",
    "tac": 7,
    "pci": 1,
}

_BASE_N78_40 = {
    **_BASE_N78,
    "channel_bandwidth_MHz": 40,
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


# --- Runnable PDSCH conformance cases ----------------------------------------

RUNNABLE_CASES = [
    # Baseline
    {
        "name": "pdsch_baseline",
        "dimension": "baseline",
        "spec_ref": "TS 38.214 §5.1 (Type 1 FDRA, non-interleaved, qam256, dmrs_add_pos=2, 16 HARQs)",
        "description": "Baseline n78 20 MHz 30 kHz: FDRA type1, non-interleaved, qam256, dmrs_add_pos=2, S=2 L=12",
        "cell_cfg": _cell(_BASE_N78),
    },
    # FDRA (Type 0, Dynamic Switch, RBG Config1/2, RB windows & narrow grants)
    {
        "name": "pdsch_fdra_type0_rbg1",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2.1 (Type 0 RBG bitmap, config1: P=4 on 51 PRBs)",
        "description": "FDRA Type 0 RBG bitmap with rbg_size=config1 (P=4 RBs/RBG on 51 PRBs)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"resource_allocation": "type0", "rbg_size": "config1"}}),
    },
    {
        "name": "pdsch_fdra_type0_rbg2",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2.1 (Type 0 RBG bitmap, config2: P=8 on 51 PRBs)",
        "description": "FDRA Type 0 RBG bitmap with rbg_size=config2 (P=8 RBs/RBG on 51 PRBs)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"resource_allocation": "type0", "rbg_size": "config2"}}),
    },
    {
        "name": "pdsch_fdra_type0_rbg2_40m",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2.1 (Type 0 RBG bitmap, config2: P=16 on 106 PRBs)",
        "description": "n78 40 MHz (106 PRBs) FDRA Type 0 with rbg_size=config2 (P=16 RBs/RBG)",
        "cell_cfg": _cell(_BASE_N78_40, {"pdsch": {"resource_allocation": "type0", "rbg_size": "config2"}}),
    },
    {
        "name": "pdsch_fdra_dynamic_switch_rbg1",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2 (dynamicSwitch Type 0/1 in DCI 1_1, config1)",
        "description": "FDRA dynamic_switch (Type 0 / Type 1 bit in DCI 1_1) with rbg_size=config1",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"resource_allocation": "dynamic_switch", "rbg_size": "config1"}}),
    },
    {
        "name": "pdsch_fdra_dynamic_switch_rbg2",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2 (dynamicSwitch Type 0/1 in DCI 1_1, config2)",
        "description": "FDRA dynamic_switch (Type 0 / Type 1 bit in DCI 1_1) with rbg_size=config2",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"resource_allocation": "dynamic_switch", "rbg_size": "config2"}}),
    },
    {
        "name": "pdsch_fdra_rb_window_upper",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2.2 (Type 1 RIV non-zero RB_start >= 25)",
        "description": "Upper-half RB window [25..51) exercising non-zero Type 1 RIV RB_start",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"start_rb": 25, "end_rb": 51}}),
    },
    {
        "name": "pdsch_fdra_rb_window_mid",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2.2 (Type 1 RIV mid-band [10..35))",
        "description": "Mid-band RB window [10..35) with both start and end inset from BWP edges",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"start_rb": 10, "end_rb": 35}}),
    },
    {
        "name": "pdsch_fdra_narrow_max4rb",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2.2 (narrow 1..4 RB PDSCH grants)",
        "description": "Narrow PDSCH allocation capped to [1..4] RBs (small TBS / BG2 codeblocks)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"min_rb_size": 1, "max_rb_size": 4}}),
    },
    {
        "name": "pdsch_fdra_min10_max20rb",
        "dimension": "fdra",
        "spec_ref": "TS 38.214 §5.1.2.2.2 (bounded 10..20 RB PDSCH grants)",
        "description": "Bounded PDSCH allocation size [10..20] RBs",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"min_rb_size": 10, "max_rb_size": 20}}),
    },
    # VRB-to-PRB Interleaving (TS 38.211 §7.3.1.6)
    {
        "name": "pdsch_vrb_interleave_l2",
        "dimension": "vrb_interleave",
        "spec_ref": "TS 38.211 §7.3.1.6 (interleaved VRB-to-PRB mapping, L=2)",
        "description": "n78 30 kHz VRB-to-PRB interleaving with bundle size L=2",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"interleaving_bundle_size": 2}}),
    },
    {
        "name": "pdsch_vrb_interleave_l4",
        "dimension": "vrb_interleave",
        "spec_ref": "TS 38.211 §7.3.1.6 (interleaved VRB-to-PRB mapping, L=4)",
        "description": "n78 30 kHz VRB-to-PRB interleaving with bundle size L=4",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"interleaving_bundle_size": 4}}),
    },
    {
        "name": "pdsch_vrb_interleave_l2_15k",
        "dimension": "vrb_interleave",
        "spec_ref": "TS 38.211 §7.3.1.6 (15 kHz FDD interleaved VRB-to-PRB, L=2, 106 PRBs)",
        "description": "n3 15 kHz FDD (106 PRBs) VRB-to-PRB interleaving with bundle size L=2",
        "cell_cfg": _cell(_BASE_N3, {"pdsch": {"interleaving_bundle_size": 2}}),
    },
    # MCS Tables & Modulation Orders (TS 38.214 §5.1.3.1)
    {
        "name": "pdsch_mcs_qam64_qpsk",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-1 (qam64 table forced QPSK MCS 0..4)",
        "description": "64QAM MCS table clamped to QPSK range [0..4]",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"mcs_table": "qam64", "min_ue_mcs": 0, "max_ue_mcs": 4}}),
    },
    {
        "name": "pdsch_mcs_qam64_16qam",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-1 (qam64 table forced 16QAM MCS 10..16)",
        "description": "64QAM MCS table clamped to 16QAM range [10..16]",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"mcs_table": "qam64", "min_ue_mcs": 10, "max_ue_mcs": 16}}),
    },
    {
        "name": "pdsch_mcs_qam64_64qam_max28",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-1 (qam64 table 64QAM up to MCS 28)",
        "description": "64QAM MCS table clamped to 64QAM range [17..28]",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"mcs_table": "qam64", "min_ue_mcs": 17, "max_ue_mcs": 28}}),
    },
    {
        "name": "pdsch_mcs_qam256_high",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-2 (qam256 table forced 256QAM MCS 20..27)",
        "description": "256QAM MCS table forced into 256QAM range [20..27]",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"mcs_table": "qam256", "min_ue_mcs": 20, "max_ue_mcs": 27}}),
    },
    {
        "name": "pdsch_mcs_qam64lowse",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 Table 5.1.3.1-3 (qam64LowSE URLLC MCS table)",
        "description": "64QAM Low-SE MCS table (Table 5.1.3.1-3, MCS [0..15])",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"mcs_table": "qam64lowse", "min_ue_mcs": 0, "max_ue_mcs": 15}}),
    },
    {
        "name": "pdsch_mcs_fixed_sib1_rar_9",
        "dimension": "mcs",
        "spec_ref": "TS 38.214 §5.1.3.1 (high QPSK MCS=9 for SIB1 and RAR PDSCH)",
        "description": "Non-default common PDSCH MCS: fixed_sib1_mcs=9 and fixed_rar_mcs=9",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"fixed_sib1_mcs": 9, "fixed_rar_mcs": 9}}),
    },
    # PDSCH DMRS (TS 38.211 §7.4.1.1)
    {
        "name": "pdsch_dmrs_add_pos_0",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 7.4.1.1.2-3 (dmrs-AdditionalPosition=pos0, single front-loaded DMRS)",
        "description": "PDSCH DMRS additional position 0 (front-loaded symbol only)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"dmrs_additional_position": 0}}),
    },
    {
        "name": "pdsch_dmrs_add_pos_1",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 7.4.1.1.2-3 (dmrs-AdditionalPosition=pos1)",
        "description": "PDSCH DMRS additional position 1 (2 DMRS symbols per slot)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"dmrs_additional_position": 1}}),
    },
    {
        "name": "pdsch_dmrs_add_pos_3",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 7.4.1.1.2-3 (dmrs-AdditionalPosition=pos3, 4 DMRS symbols/slot)",
        "description": "PDSCH DMRS additional position 3 (max 4 DMRS symbols per slot with pos2)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"dmrs_additional_position": 3}}),
    },
    {
        "name": "pdsch_dmrs_pos3_add_pos_1",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 Table 7.4.1.1.2-3 (dmrs-TypeA-Position=pos3 + add_pos=1)",
        "description": "MIB dmrs-TypeA-Position=pos3 (via coreset0_index=5) combined with dmrs_additional_position=1",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"common": {"coreset0_index": 5}},
            "pdsch": {"dmrs_additional_position": 1},
        }),
    },
    # TDRA (S/L combinations, partial/special slots, Rel-16 repetitions)
    {
        "name": "pdsch_tdra_s1_l13",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 Table 5.1.2.1-1 (Mapping Type A S=1, L=13)",
        "description": "Full-slot PDSCH starting at symbol 1 (S=1, L=13 via 1-symbol CORESET#0/#1)",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"common": {"coreset0_index": 10}, "dedicated": {"coreset1_duration": 1}},
        }),
    },
    {
        "name": "pdsch_tdra_s3_l11",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 Table 5.1.2.1-1 (Mapping Type A S=3, L=11)",
        "description": "Full-slot PDSCH starting at symbol 3 (S=3, L=11 via 3-symbol CORESET#0/#1)",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"coreset0_index": 5}}}),
    },
    {
        "name": "pdsch_tdra_special_slot_6dl",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §5.1.2.1 (short special-slot PDSCH S=2, L=4)",
        "description": "TDD special slot with 6 DL symbols exercising short PDSCH TDRA (S=2, L=4)",
        "cell_cfg": _cell(_BASE_N78, {
            "tdd_ul_dl_cfg": {
                "dl_ul_tx_period": 10, "nof_dl_slots": 6, "nof_dl_symbols": 6,
                "nof_ul_slots": 3, "nof_ul_symbols": 4,
            },
        }),
    },
    {
        "name": "pdsch_tdra_rep_2_cqi15",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §5.1.2.1 Rel-16 (PDSCH TDRA repetitionNumber=2)",
        "description": "Rel-16 dynamic PDSCH repetitions (max_nof_rep=2, cqi_rep_threshold=15.0)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"max_nof_rep": 2, "cqi_rep_threshold": 15.0}}),
    },
    # HARQ Processes & RV Sequence
    {
        "name": "pdsch_harq_2_procs",
        "dimension": "harq",
        "spec_ref": "TS 38.331 nrofHARQ-ProcessesForPDSCH=n2",
        "description": "Minimum 2 DL HARQ processes",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"nof_harqs": 2}}),
    },
    {
        "name": "pdsch_harq_4_procs",
        "dimension": "harq",
        "spec_ref": "TS 38.331 nrofHARQ-ProcessesForPDSCH=n4",
        "description": "4 DL HARQ processes",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"nof_harqs": 4}}),
    },
    {
        "name": "pdsch_harq_8_procs",
        "dimension": "harq",
        "spec_ref": "TS 38.331 nrofHARQ-ProcessesForPDSCH=n8",
        "description": "8 DL HARQ processes",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"nof_harqs": 8}}),
    },
    {
        "name": "pdsch_harq_rv_0_only",
        "dimension": "harq",
        "spec_ref": "TS 38.214 §5.1.2.1 (rv_sequence=[0])",
        "description": "PDSCH RV sequence fixed to [0]",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"rv_sequence": [0]}}),
    },
    {
        "name": "pdsch_harq_rv_0321",
        "dimension": "harq",
        "spec_ref": "TS 38.214 §5.1.2.1 (alternate rv_sequence=[0, 3, 2, 1])",
        "description": "PDSCH alternate RV sequence [0, 3, 2, 1]",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"rv_sequence": [0, 3, 2, 1]}}),
    },
    # MIMO Layers / Rank (TS 38.214 §5.2.2)
    {
        "name": "pdsch_mimo_2t2r_rank1",
        "dimension": "mimo",
        "spec_ref": "TS 38.214 §5.2.2 (2T2R capped at max_rank=1)",
        "description": "2T2R cell with PDSCH max_rank=1 (single-layer precoding on 2 ports)",
        "cell_cfg": _cell(_BASE_N78, {"nof_antennas_dl": 2, "nof_antennas_ul": 2, "pdsch": {"max_rank": 1}}),
    },
    {
        "name": "pdsch_mimo_2t2r_rank2",
        "dimension": "mimo",
        "spec_ref": "TS 38.214 §5.2.2 (2T2R 2-layer SU-MIMO)",
        "description": "2T2R cell with PDSCH max_rank=2 (2-layer SU-MIMO)",
        "cell_cfg": _cell(_BASE_N78, {"nof_antennas_dl": 2, "nof_antennas_ul": 2, "pdsch": {"max_rank": 2}}),
    },
    {
        "name": "pdsch_mimo_4t4r_rank2",
        "dimension": "mimo",
        "spec_ref": "TS 38.214 §5.2.2 (4T4R capped at max_rank=2)",
        "description": "4T4R cell with PDSCH max_rank=2 (2-layer precoding across 4 DL ports)",
        "cell_cfg": _cell(_BASE_N78, {"nof_antennas_dl": 4, "nof_antennas_ul": 4, "pdsch": {"max_rank": 2}}),
    },
    {
        "name": "pdsch_mimo_4t4r_rank4",
        "dimension": "mimo",
        "spec_ref": "TS 38.214 §5.2.2 (4T4R 4-layer SU-MIMO)",
        "description": "4T4R cell with PDSCH max_rank=4 (4-layer single-codeword SU-MIMO)",
        "cell_cfg": _cell(_BASE_N78, {"nof_antennas_dl": 4, "nof_antennas_ul": 4, "pdsch": {"max_rank": 4}}),
    },
    # CSI-RS Multiplexing & DC Offset
    {
        "name": "pdsch_csirs_mux_disabled",
        "dimension": "rate_match",
        "spec_ref": "TS 38.214 §5.1.4.2 (PDSCH/CSI-RS multiplexing disabled)",
        "description": "CSI-RS and PDSCH slot multiplexing disabled (no CSI-RS RE puncturing/rate-matching)",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"enable_csi_rs_pdsch_multiplexing": False}}),
    },
    {
        "name": "pdsch_dc_offset_outside",
        "dimension": "dc_offset",
        "spec_ref": "TS 38.331 txDirectCurrentLocation=outside (3301)",
        "description": "DL carrier txDirectCurrentLocation set to outside carrier",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"dc_offset": "outside"}}),
    },
    {
        "name": "pdsch_dc_offset_sc12",
        "dimension": "dc_offset",
        "spec_ref": "TS 38.331 txDirectCurrentLocation shifted by +12 subcarriers",
        "description": "DL carrier txDirectCurrentLocation shifted +12 subcarriers from center",
        "cell_cfg": _cell(_BASE_N78, {"pdsch": {"dc_offset": "12"}}),
    },
]

# --- 3GPP PDSCH cases that OCUDU cannot run (verified against OCUDU source) --

OCUDU_UNSUPPORTED = [
    {
        "name": "pdsch_mapping_type_b",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §5.1.2.1 (PDSCH Mapping Type B / mini-slot L in {2, 4, 7})",
        "ocudu_ref": "lib/scheduler/config/time_domain_resource_helper.cpp:189,218",
        "reason": "OCUDU generate_dedicated_pdsch_td_res_list() only generates sch_mapping_type::typeA allocations.",
    },
    {
        "name": "pdsch_cross_slot_k0_gt_0",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §5.1.2.1 (cross-slot scheduling k0 > 0)",
        "ocudu_ref": "lib/scheduler/config/time_domain_resource_helper.cpp:131,184,189,217",
        "reason": "OCUDU explicitly notes 'k0 > 0 not supported yet' and always sets k0 = 0.",
    },
    {
        "name": "pdsch_dmrs_config_type2",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 §7.4.1.1 (DMRS Configuration Type 2, 6 CDM groups)",
        "ocudu_ref": "lib/scheduler/config/ue_configuration.cpp:279, du_high_config_cli11_schema.cpp:260-477",
        "reason": "OCUDU hardcodes pdsch_dmrs_A_type = dmrs_config_type::type1 with no YAML option for Type 2.",
    },
    {
        "name": "pdsch_dmrs_double_symbol_len2",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 §7.4.1.1 (DMRS maxLength=len2 double-symbol DMRS)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:260-477",
        "reason": "OCUDU exposes no YAML knob for double-symbol (len2) PDSCH DMRS.",
    },
    {
        "name": "pdsch_custom_scrambling_ids",
        "dimension": "dmrs",
        "spec_ref": "TS 38.211 §7.3.1.1 / §7.4.1.1.1 (dataScramblingIdentityPDSCH, scramblingID0/1)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:260-477",
        "reason": "OCUDU exposes no YAML configuration for custom PDSCH data or DMRS scrambling IDs (always uses cell PCI).",
    },
    {
        "name": "pdsch_two_codewords_5_to_8_layers",
        "dimension": "mimo",
        "spec_ref": "TS 38.214 §5.1.3.2 (maxNrofCodeWordsScheduledByDCI=n2, 5..8 spatial layers)",
        "ocudu_ref": "du_high_config_validator.cpp:348-354, scheduler_cell_config_validator.cpp:373",
        "reason": "OCUDU caps max_rank <= MAX_NOF_LAYERS_PER_CODEWORD (= 4), supporting single codeword only.",
    },
    {
        "name": "pdsch_cbg_retransmission",
        "dimension": "harq",
        "spec_ref": "TS 38.214 §5.1.7 (PDSCH-CodeBlockGroupTransmission, CBGTI/CBGFI in DCI 1_1)",
        "ocudu_ref": "lib/scheduler/config/ue_configuration.cpp:285, du_high_config_cli11_schema.cpp:260-477",
        "reason": "OCUDU hardcodes cbg_flush_indicator = false and does not implement CBG-based PDSCH retransmissions.",
    },
    {
        "name": "pdsch_dynamic_prb_bundling",
        "dimension": "prb_bundling",
        "spec_ref": "TS 38.214 §5.1.2.3 (prb-BundlingType=dynamicBundling or static n2)",
        "ocudu_ref": "lib/scheduler/config/ue_configuration.cpp:251, asn1_rrc_config_helpers.cpp:1297-1308",
        "reason": "OCUDU hardcodes dynamic_prb_bundling = false and exposes no YAML option to vary static PRB bundle size.",
    },
    {
        "name": "pdsch_dl_ptrs",
        "dimension": "ptrs",
        "spec_ref": "TS 38.211 §7.4.1.2 (PTRS-DownlinkConfig phase-tracking reference signals)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:260-477",
        "reason": "OCUDU exposes no DL PT-RS configuration.",
    },
    {
        "name": "pdsch_xoverhead_tbs_scaling",
        "dimension": "tbs",
        "spec_ref": "TS 38.214 §5.1.3.2 (xOverhead in {xOh6, xOh12, xOh18})",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:260-477, asn1_rrc_config_helpers.cpp:2766-2775",
        "reason": "While ASN.1 encoding exists, OCUDU exposes no YAML option to configure PDSCH xOverhead.",
    },
    {
        "name": "pdsch_slot_aggregation_factor",
        "dimension": "tdra",
        "spec_ref": "TS 38.214 §5.1.2.1 (Rel-15 pdsch-AggregationFactor in {n2, n4, n8})",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:260-477",
        "reason": "OCUDU exposes Rel-16 TDRA max_nof_rep but not Rel-15 pdsch-AggregationFactor.",
    },
    {
        "name": "pdsch_custom_rate_match_patterns",
        "dimension": "rate_match",
        "spec_ref": "TS 38.214 §5.1.4 (RateMatchPattern RB/symbol bitmaps, LTE-CRS rate matching, aperiodic ZP-CSI-RS)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:260-477",
        "reason": "OCUDU exposes no custom rateMatchPattern or LTE-CRS rate-matching configuration.",
    },
    {
        "name": "pdsch_32_harqs_and_disabled_feedback_tn",
        "dimension": "harq",
        "spec_ref": "TS 38.331 Rel-17 (32 DL HARQ processes & harq-FeedbackDisabled on TN bands)",
        "ocudu_ref": "du_high_config_validator.cpp:362-370",
        "reason": "OCUDU restricts nof_harqs=32 and harq_feedback_disabled strictly to NTN bands.",
    },
]


def build_plan(case):
    """Turn a runnable PDSCH case definition into a `matrix.run_cell`-compatible plan."""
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


def run_pdsch_case(case, out_dir, duration, core=False, payload_duration=3.0,
                   container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "state": "SKIP", "reason": plan["error"],
            "checks": {}, "milestones": {}, "derived": None, "cell": None, "exit_codes": [],
        }
    row = {"name": case["name"], "files": ["pdsch_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    return phy_checks.apply(res, case, out_dir, "pdsch")


def report(verdicts, out_dir):
    lines = [
        "# PDSCH Conformance Suite Report",
        "",
        "## Runnable PDSCH Test Cases",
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
        f"## 3GPP PDSCH Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "pdsch_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:32s} {matrix._detail(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported PDSCH cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated PDSCH case names")
    parser.add_argument("--dimension", default="", help="filter by PDSCH dimension")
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
                        help="list all runnable and OCUDU-unsupported PDSCH cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable PDSCH Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:32s} [{case['dimension']:14s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP PDSCH Cases ({len(OCUDU_UNSUPPORTED)}) ===")
        for idx, u in enumerate(OCUDU_UNSUPPORTED, 1):
            print(f"{idx:2d}. {u['name']:38s} [{u['dimension']:12s}] {u['reason']}")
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
        print("no PDSCH case selected", file=sys.stderr)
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
            item = run_pdsch_case(case, out_dir, opts.duration, core=opts.core,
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
