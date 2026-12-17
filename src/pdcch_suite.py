#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP PDCCH conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP PDCCH dimension supported by the pinned OCUDU snapshot
(CORESET#0, SearchSpace#0, SearchSpace#1 CSS, CORESET#1 geometry/duration,
SearchSpace#2 aggregation levels 1/2/4/8/16, USS vs Type3-CSS, fallback
DCI 0_0/1_0 vs 0_1/1_1, and MIMO DCI), and keeps an explicit ledger of
3GPP PDCCH configurations that OCUDU itself cannot run.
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
OUT = ROOT.parent / "results/pdcch"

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

# TS 38.214 §5.1.3.1: fallback DCI 1_0/0_0 uses 64QAM MCS table (not 256QAM).
_QAM64 = {
    "pdsch": {"mcs_table": "qam64"},
    "pusch": {"mcs_table": "qam64"},
}


def _cell(base, *overrides):
    return derive.merge(base, *overrides)


# --- Runnable PDCCH conformance cases ----------------------------------------

RUNNABLE_CASES = [
    # Baseline
    {
        "name": "pdcch_baseline",
        "dimension": "baseline",
        "spec_ref": "TS 38.213 §10.1/§13 (default CORESET#0/1, SS#0/1/2, USS DCI 0_1/1_1)",
        "description": "Baseline n78 20 MHz 30 kHz: default CORESET#0/1 (2 sym, 48 RBs), SS#1 AL4, SS#2 USS DCI 0_1/1_1",
        "cell_cfg": _cell(_BASE_N78),
    },
    # CORESET#0 (interleaved L=6, R=2, TS 38.213 Table 13-1 & Table 13-4)
    {
        "name": "pdcch_cs0_24rb_2sym",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-4 index 0 (24 RBs, 2 sym, 8 CCEs, offset=0)",
        "description": "n78 30 kHz CORESET#0 index 0: 24 RBs, 2 symbols (8 CCEs), offset 0",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"coreset0_index": 0}}}),
    },
    {
        "name": "pdcch_cs0_24rb_3sym",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-4 index 5 (24 RBs, 3 sym, 12 CCEs, dmrs-TypeA-Position=pos3)",
        "description": "n78 30 kHz CORESET#0 index 5: 24 RBs, 3 symbols (12 CCEs, implies pos3)",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"coreset0_index": 5}}}),
    },
    {
        "name": "pdcch_cs0_48rb_1sym",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-4 index 10 (48 RBs, 1 sym, 8 CCEs, offset=12)",
        "description": "n78 30 kHz CORESET#0 index 10: 48 RBs, 1 symbol (8 CCEs), offset 12",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"coreset0_index": 10}}}),
    },
    {
        "name": "pdcch_cs0_48rb_2sym",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-4 index 13 (48 RBs, 2 sym, 16 CCEs)",
        "description": "n78 30 kHz CORESET#0 index 13: 48 RBs, 2 symbols (16 CCEs)",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"coreset0_index": 13}}}),
    },
    {
        "name": "pdcch_cs0_max_dur_1",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-4 (auto CORESET#0 capped to 1 symbol)",
        "description": "n78 30 kHz auto-derived CORESET#0 with max_coreset0_duration=1",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"max_coreset0_duration": 1}}}),
    },
    {
        "name": "pdcch_cs0_15khz_24rb_2sym",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-1 index 0 (15 kHz, 24 RBs, 2 sym, 8 CCEs)",
        "description": "n3 15 kHz FDD CORESET#0 index 0: 24 RBs, 2 symbols (8 CCEs)",
        "cell_cfg": _cell(_BASE_N3, {"pdcch": {"common": {"coreset0_index": 0}}}),
    },
    {
        "name": "pdcch_cs0_15khz_48rb_1sym",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-1 index 6 (15 kHz, 48 RBs, 1 sym, 8 CCEs)",
        "description": "n3 15 kHz FDD CORESET#0 index 6: 48 RBs, 1 symbol (8 CCEs)",
        "cell_cfg": _cell(_BASE_N3, {"pdcch": {"common": {"coreset0_index": 6}}}),
    },
    {
        "name": "pdcch_cs0_15khz_96rb_1sym",
        "dimension": "coreset0",
        "spec_ref": "TS 38.213 Table 13-1 index 12 (15 kHz, 96 RBs, 1 sym, 16 CCEs)",
        "description": "n3 15 kHz FDD CORESET#0 index 12: 96 RBs, 1 symbol (16 CCEs)",
        "cell_cfg": _cell(_BASE_N3, {"pdcch": {"common": {"coreset0_index": 12}}}),
    },
    # SearchSpace#0 (Type0-PDCCH CSS, TS 38.213 Table 13-11)
    {
        "name": "pdcch_ss0_idx_2",
        "dimension": "searchspace0",
        "spec_ref": "TS 38.213 Table 13-11 row 2 (O=2, M=1, first_symbol=0)",
        "description": "n78 SearchSpace#0 index 2 (O=2, M=1)",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"ss0_index": 2}}}),
    },
    {
        "name": "pdcch_ss0_idx_4",
        "dimension": "searchspace0",
        "spec_ref": "TS 38.213 Table 13-11 row 4 (O=5, M=1, first_symbol=0)",
        "description": "n78 SearchSpace#0 index 4 (O=5, M=1)",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"ss0_index": 4}}}),
    },
    {
        "name": "pdcch_ss0_idx_8",
        "dimension": "searchspace0",
        "spec_ref": "TS 38.213 Table 13-11 row 8 (O=0, M=2, first_symbol=0)",
        "description": "n78 SearchSpace#0 index 8 (O=0, M=2)",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"ss0_index": 8}}}),
    },
    {
        "name": "pdcch_ss0_idx_10_sym1",
        "dimension": "searchspace0",
        "spec_ref": "TS 38.213 Table 13-11 row 10 (O=0, M=1, first_symbol=1)",
        "description": "n78 SearchSpace#0 index 10 placing CORESET#0 at starting symbol 1",
        "cell_cfg": _cell(_BASE_N78, {"pdcch": {"common": {"ss0_index": 10}}}),
    },
    {
        "name": "pdcch_ss0_15khz_idx_9",
        "dimension": "searchspace0",
        "spec_ref": "TS 38.213 Table 13-11 row 9 (15 kHz, O=5, M=2, max OCUDU 15 kHz ss0_index)",
        "description": "n3 15 kHz FDD SearchSpace#0 index 9 (O=5, M=2)",
        "cell_cfg": _cell(_BASE_N3, {"pdcch": {"common": {"ss0_index": 9}}}),
    },
    # SearchSpace#1 (Common SearchSpace for RAR / Msg4 / Paging / Fallback)
    {
        "name": "pdcch_ss1_multi_al",
        "dimension": "ss1_css",
        "spec_ref": "TS 38.213 §10.1 (CSS SearchSpace#1 mixed AL2/4/8/16)",
        "description": "CSS SearchSpace#1 with mixed AL candidates [0,2,2,2,1] on 16-CCE CORESET#0",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"common": {"coreset0_index": 13, "ss1_n_candidates": [0, 2, 2, 2, 1]}},
        }),
    },
    # CORESET#1 Geometry & Duration (Dedicated Non-Interleaved CORESET)
    {
        "name": "pdcch_cs1_narrow_12rb",
        "dimension": "coreset1",
        "spec_ref": "TS 38.211 §7.3.2.2 (narrow 12-RB CORESET#1, 2 sym = 4 CCEs)",
        "description": "Narrow CORESET#1: 12 RBs (CRBs 0..12), 2 symbols = 4 CCEs total",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"coreset1_l_crb": 12, "coreset1_duration": 2}},
        }),
    },
    {
        "name": "pdcch_cs1_mid_24rb_off12",
        "dimension": "coreset1",
        "spec_ref": "TS 38.211 §7.3.2.2 (non-zero RB start=12, 24 RBs)",
        "description": "Mid-band CORESET#1: CRBs [12..36), non-zero frequencyDomainResources bit offset",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"coreset1_rb_start": 12, "coreset1_l_crb": 24}},
        }),
    },
    {
        "name": "pdcch_cs1_upper_24rb_off24",
        "dimension": "coreset1",
        "spec_ref": "TS 38.211 §7.3.2.2 (upper-band RB start=24, 24 RBs)",
        "description": "Upper-band CORESET#1: CRBs [24..48) in 51-PRB BWP",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"coreset1_rb_start": 24, "coreset1_l_crb": 24}},
        }),
    },
    {
        "name": "pdcch_cs1_dur_1",
        "dimension": "coreset1",
        "spec_ref": "TS 38.211 §7.3.2.2 (1-symbol CORESET#1)",
        "description": "1-symbol CORESET#1 across 48 RBs (8 CCEs) while CORESET#0 is 2 symbols",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"coreset1_duration": 1}},
        }),
    },
    {
        "name": "pdcch_cs1_dur_3",
        "dimension": "coreset1",
        "spec_ref": "TS 38.211 §7.3.2.2 (3-symbol CORESET#1, dmrs-TypeA-Position=pos3)",
        "description": "3-symbol CORESET#1 across 48 RBs (24 CCEs, requires MIB dmrs-TypeA-Position=pos3)",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"coreset1_duration": 3}},
        }),
    },
    # SearchSpace#2 Aggregation Levels & Candidate Budgets
    {
        "name": "pdcch_ss2_al1_only",
        "dimension": "ss2_al",
        "spec_ref": "TS 38.213 §10.1 (USS SearchSpace#2 AL1 only)",
        "description": "Dedicated SearchSpace#2 forced to AL1 only ([8,0,0,0,0]) for DCI 0_1/1_1",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"ss2_n_candidates": [8, 0, 0, 0, 0]}},
        }),
    },
    {
        "name": "pdcch_ss2_al2_only",
        "dimension": "ss2_al",
        "spec_ref": "TS 38.213 §10.1 (USS SearchSpace#2 AL2 only)",
        "description": "Dedicated SearchSpace#2 forced to AL2 only ([0,4,0,0,0]) for DCI 0_1/1_1",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"ss2_n_candidates": [0, 4, 0, 0, 0]}},
        }),
    },
    {
        "name": "pdcch_ss2_al4_only",
        "dimension": "ss2_al",
        "spec_ref": "TS 38.213 §10.1 (USS SearchSpace#2 AL4 only)",
        "description": "Dedicated SearchSpace#2 forced to AL4 only ([0,0,4,0,0]) for DCI 0_1/1_1",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"ss2_n_candidates": [0, 0, 4, 0, 0]}},
        }),
    },
    {
        "name": "pdcch_ss2_al8_only",
        "dimension": "ss2_al",
        "spec_ref": "TS 38.213 §10.1 (USS SearchSpace#2 AL8 only)",
        "description": "Dedicated SearchSpace#2 forced to AL8 only ([0,0,0,2,0]) on 16-CCE CORESET#1",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"coreset1_duration": 2, "ss2_n_candidates": [0, 0, 0, 2, 0]}},
        }),
    },
    {
        "name": "pdcch_ss2_al16_only",
        "dimension": "ss2_al",
        "spec_ref": "TS 38.213 §10.1 (USS SearchSpace#2 AL16 only)",
        "description": "Dedicated SearchSpace#2 forced to AL16 only ([0,0,0,0,1]) on 16-CCE CORESET#1",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {"coreset1_duration": 2, "ss2_n_candidates": [0, 0, 0, 0, 1]}},
        }),
    },
    {
        "name": "pdcch_ss2_all_als_cqi_neg15",
        "dimension": "ss2_al",
        "spec_ref": "TS 38.213 §10.1 (mixed AL1/2/4/8/16 with al_cqi_offset=-15)",
        "description": "All 5 ALs [2,2,2,2,1] enabled with al_cqi_offset=-15.0 biasing dynamic AL high",
        "cell_cfg": _cell(_BASE_N78, {
            "pdcch": {"dedicated": {
                "coreset1_duration": 2,
                "ss2_n_candidates": [2, 2, 2, 2, 1],
                "al_cqi_offset": -15.0,
            }},
        }),
    },
    {
        "name": "pdcch_ss2_max_cands_40m",
        "dimension": "ss2_al",
        "spec_ref": "TS 38.213 Table 10.1-2 (near 36-candidate/slot 30 kHz limit)",
        "description": "n78 40 MHz (106 PRBs, 34 CCEs) with [4,4,4,2,1] USS candidates (32/36 monitored/slot)",
        "cell_cfg": _cell(_BASE_N78_40, {
            "pdcch": {"dedicated": {"coreset1_duration": 2, "ss2_n_candidates": [4, 4, 4, 2, 1]}},
        }),
    },
    # SearchSpace#2 Type & DCI Formats (USS vs Type3-CSS, 0_0/1_0 vs 0_1/1_1, MIMO)
    {
        "name": "pdcch_ss2_uss_fallback_00_10",
        "dimension": "dci_format",
        "spec_ref": "TS 38.212 §7.3.1 (USS SearchSpace#2 with fallback DCI 0_0/1_0)",
        "description": "UE-specific SearchSpace#2 monitoring fallback DCI 0_0/1_0 (C-RNTI scrambling + USS hashing)",
        "cell_cfg": _cell(_BASE_N78, _QAM64, {
            "pdcch": {"dedicated": {"dci_format_0_1_and_1_1": False}},
        }),
    },
    {
        "name": "pdcch_ss2_css_type3_00_10",
        "dimension": "dci_format",
        "spec_ref": "TS 38.213 §10.1 (Type3-CSS SearchSpace#2 in CORESET#1, DCI 0_0/1_0)",
        "description": "SearchSpace#2 configured as Common SearchSpace (Type3-CSS, n_RNTI=0 scrambling, DCI 0_0/1_0)",
        "cell_cfg": _cell(_BASE_N78, _QAM64, {
            "pdcch": {"dedicated": {"ss2_type": "common", "dci_format_0_1_and_1_1": False}},
        }),
    },
    {
        "name": "pdcch_ss2_uss_2x2_mimo",
        "dimension": "dci_format",
        "spec_ref": "TS 38.212 §7.3.1.1.2/7.3.1.2.2 (2T2R MIMO DCI 0_1/1_1 with TPMI/rank/ports)",
        "description": "n78 2T2R MIMO USS DCI 0_1/1_1 carrying precoding/rank/antenna-port fields",
        "cell_cfg": _cell(_BASE_N78, {"nof_antennas_dl": 2, "nof_antennas_ul": 2}),
    },
    {
        "name": "pdcch_ss2_css_15khz_fdd",
        "dimension": "dci_format",
        "spec_ref": "TS 38.213 §10.1 (15 kHz FDD Type3-CSS SearchSpace#2, DCI 0_0/1_0)",
        "description": "n3 15 kHz FDD with SearchSpace#2 as Type3-CSS (DCI 0_0/1_0)",
        "cell_cfg": _cell(_BASE_N3, _QAM64, {
            "pdcch": {"dedicated": {"ss2_type": "common", "dci_format_0_1_and_1_1": False}},
        }),
    },
]

# --- 3GPP PDCCH cases that OCUDU cannot run (verified against OCUDU source) --

OCUDU_UNSUPPORTED = [
    {
        "name": "pdcch_cs1_interleaved_mapping",
        "dimension": "coreset1",
        "spec_ref": "TS 38.211 §7.3.2.2 (cce-REG-MappingType=interleaved, reg-BundleSize {2,3,6}, interleaverSize {2,3,6}, shiftIndex)",
        "ocudu_ref": "ran_cell_config_helper.cpp:448-452, du_high_config_cli11_schema.cpp:194-247",
        "reason": "OCUDU hardcodes CORESET#1 to non-interleaved (std::nullopt) and exposes no CLI/YAML option for interleaved CCE-to-REG mapping on CORESET#1.",
    },
    {
        "name": "pdcch_cs1_precoder_all_contiguous",
        "dimension": "coreset1",
        "spec_ref": "TS 38.331 ControlResourceSet precoderGranularity=allContiguousRBs",
        "ocudu_ref": "ran_cell_config_helper.cpp:452, du_high_config_cli11_schema.cpp:194-247",
        "reason": "OCUDU hardcodes CORESET#1 precoderGranularity to sameAsREG-bundle; allContiguousRBs is not configurable.",
    },
    {
        "name": "pdcch_custom_dmrs_scrambling_id",
        "dimension": "coreset1",
        "spec_ref": "TS 38.211 §7.3.2.3 / §7.4.1.3.1 (pdcch-DMRS-ScramblingID in 0..65535)",
        "ocudu_ref": "ran_cell_config_helper.cpp:448-452, du_high_config_cli11_schema.cpp:194-247",
        "reason": "OCUDU leaves pdcch-DMRS-ScramblingID unset (always defaults to cell PCI) and exposes no YAML knob.",
    },
    {
        "name": "pdcch_cs1_noncontiguous_bitmap",
        "dimension": "coreset1",
        "spec_ref": "TS 38.331 ControlResourceSet frequencyDomainResources (45-bit arbitrary non-contiguous bitmap)",
        "ocudu_ref": "du_high_config_translators.cpp:1098-1110",
        "reason": "OCUDU only fills a single contiguous 6-RB block span [coreset1_rb_start .. coreset1_rb_start + coreset1_l_crb).",
    },
    {
        "name": "pdcch_ss_nonzero_monitoring_symbols",
        "dimension": "searchspace_time",
        "spec_ref": "TS 38.331 SearchSpace monitoringSymbolsWithinSlot (start symbol > 0 or multiple occasions/slot)",
        "ocudu_ref": "ran_cell_config_helper.cpp:458-460, du_cell_config_validation.cpp:102-107",
        "reason": "OCUDU hardcodes monitoringSymbolsWithinSlot to symbol 0 only for SS#1/SS#2 and notes the scheduler only schedules PDCCH from symbol 0.",
    },
    {
        "name": "pdcch_ss_slot_periodicity_offset_duration",
        "dimension": "searchspace_time",
        "spec_ref": "TS 38.331 SearchSpace monitoringSlotPeriodicityAndOffset (sl2..sl2560) and duration > 1",
        "ocudu_ref": "ran_cell_config_helper.cpp:465-468, du_high_config_cli11_schema.cpp:170-247",
        "reason": "OCUDU hardcodes SS#1/SS#2 monitoring periodicity=1 slot, offset=0, duration=1 with no YAML options.",
    },
    {
        "name": "pdcch_multiple_dedicated_coresets_and_ss",
        "dimension": "multi_coreset",
        "spec_ref": "TS 38.331 PDCCH-Config (up to 3 CORESETs and 10 SearchSpaces per BWP)",
        "ocudu_ref": "ran_cell_config_helper.cpp:127-142, du_high_config_cli11_schema.cpp:194-247",
        "reason": "OCUDU builds only a single dedicated CORESET#1 and single dedicated SearchSpace#2 per cell.",
    },
    {
        "name": "pdcch_ss2_on_coreset0_or_common_coreset",
        "dimension": "multi_coreset",
        "spec_ref": "TS 38.331 (SearchSpace#2 linked to CORESET#0; SearchSpace#1 linked to commonControlResourceSet != 0)",
        "ocudu_ref": "ran_cell_config_helper.cpp:121,462, du_high_config_cli11_schema.cpp:170-247",
        "reason": "OCUDU hardcodes SS#1 to CORESET#0 and SS#2 to CORESET#1; neither CORESET association nor commonControlResourceSet is exposed.",
    },
    {
        "name": "pdcch_dci_format_0_2_and_1_2",
        "dimension": "dci_format",
        "spec_ref": "TS 38.212 §7.3.1.1.3 / §7.3.1.2.3 (Rel-16 compact DCI formats 0_2 and 1_2)",
        "ocudu_ref": "include/ocudu/ran/pdcch/dci_format.h:14, pdcch_resource_allocator_impl.cpp:172-241",
        "reason": "OCUDU does not implement DCI formats 0_2 or 1_2.",
    },
    {
        "name": "pdcch_group_common_dci_2_x",
        "dimension": "dci_format",
        "spec_ref": "TS 38.212 §7.3.1.3 (group-common DCI formats 2_0 SFI, 2_1 pre-emption, 2_2/2_3 TPC)",
        "ocudu_ref": "du_cell_config_validation.cpp:181, du_high_config_cli11_schema.cpp:170-247",
        "reason": "OCUDU CSS validation requires f0_0_and_f1_0 and exposes no YAML configuration for DCI 2_0/2_1/2_2/2_3.",
    },
    {
        "name": "pdcch_fr1_15khz_ss0_gt_9",
        "dimension": "searchspace0",
        "spec_ref": "TS 38.213 Table 13-11 rows 10..15 for 15 kHz (and 30 kHz rows 11/13/15 with duration >= 2)",
        "ocudu_ref": "du_cell_config_validation.cpp:104-107",
        "reason": "OCUDU explicitly rejects ss0_index > 9 on 15 kHz (and ss0_index=15 on 30 kHz with PDSCH S > 3).",
    },
    {
        "name": "pdcch_cross_carrier_and_bwp_switch_dci",
        "dimension": "dci_format",
        "spec_ref": "TS 38.213 §10.1 (CrossCarrierSchedulingConfig CIF field and DCI BWP indicator > 0)",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:170-247",
        "reason": "OCUDU configures a single initial BWP per cell with no cross-carrier scheduling or multi-BWP switching.",
    },
    {
        "name": "pdcch_tci_state_beam_switching",
        "dimension": "beamforming",
        "spec_ref": "TS 38.331 ControlResourceSet tci-StatesPDCCH-ToAddList / MAC CE TCI state indication",
        "ocudu_ref": "du_high_config_cli11_schema.cpp:194-247",
        "reason": "OCUDU exposes no PDCCH TCI-State list or dynamic MAC-CE PDCCH beam switching.",
    },
    {
        "name": "pdcch_ss1_rar_non_al4",
        "dimension": "ss1_css",
        "spec_ref": "TS 38.213 §10.1 (CSS SearchSpace#1 RAR/Msg4 at AL1, AL2, AL8, or AL16)",
        "ocudu_ref": "lib/scheduler/common_scheduling/ra_scheduler.cpp:1377,1454,1692,1804",
        "reason": "OCUDU RA scheduler hardcodes RAR/MsgB DCI aggregation level to AL4; setting ss1_n_candidates[AL4]=0 causes OCUDU to fail transmitting RAR.",
    },
]


def build_plan(case):
    """Turn a runnable PDCCH case definition into a `matrix.run_cell`-compatible plan."""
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


def run_pdcch_case(case, out_dir, duration, core=False, payload_duration=3.0,
                   container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "state": "SKIP", "reason": plan["error"],
            "checks": {}, "milestones": {}, "derived": None, "cell": None, "exit_codes": [],
        }
    row = {"name": case["name"], "files": ["pdcch_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    return phy_checks.apply(res, case, out_dir, "pdcch")


def report(verdicts, out_dir):
    lines = [
        "# PDCCH Conformance Suite Report",
        "",
        "## Runnable PDCCH Test Cases",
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
        f"## 3GPP PDCCH Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "pdcch_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:30s} {matrix._detail(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported PDCCH cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated PDCCH case names")
    parser.add_argument("--dimension", default="", help="filter by PDCCH dimension")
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
                        help="list all runnable and OCUDU-unsupported PDCCH cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable PDCCH Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:30s} [{case['dimension']:12s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP PDCCH Cases ({len(OCUDU_UNSUPPORTED)}) ===")
        for idx, u in enumerate(OCUDU_UNSUPPORTED, 1):
            print(f"{idx:2d}. {u['name']:40s} [{u['dimension']:16s}] {u['reason']}")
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
        print("no PDCCH case selected", file=sys.stderr)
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
            item = run_pdcch_case(case, out_dir, opts.duration, core=opts.core,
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
