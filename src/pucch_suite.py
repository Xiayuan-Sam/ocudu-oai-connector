#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP PUCCH conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP PUCCH dimension supported by the pinned OCUDU snapshot
(Formats 0, 1, 2, 3, and 4; common PUCCH resource sets 0..15; intra-slot
frequency hopping; Format 1 OCC & cyclic shifts; Format 2/3 multi-RB, max
payload, and max code rates; Format 3/4 additional DMRS, pi/2-BPSK, and OCC
lengths 2/4; SRS-shortened 12-symbol long PUCCH; SR periodicities & BWP-edge
resource pool geometry; HARQ-ACK timing min_k1; forced multi-slot PUCCH
repetitions n2/n4; and closed-loop PUCCH power control), and records 3GPP
PUCCH features that OCUDU cannot run.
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
OUT = ROOT.parent / "results/pucch"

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

# Compact single-UE cell resource pool so long-duration F3/F4 or wide-RB F2/F1
# configs fit comfortably inside OCUDU's 50% BWP PRB cap on 20 MHz 30 kHz (51 PRBs).
_SMALL_POOL = {
    "nof_cell_res_set_configs": 1,
    "resource_set_size": 4,
    "nof_cell_sr_res": 2,
    "nof_cell_csi_res": 1,
}


def _cell(base, *overrides):
    return derive.merge(base, *overrides)


# --- Runnable PUCCH conformance cases ----------------------------------------

RUNNABLE_CASES = [
    # Baseline
    {
        "name": "pucch_baseline",
        "dimension": "baseline",
        "spec_ref": "TS 38.213 §9.2.1 (f1_and_f2, common=11, sr=40ms, min_k1=4, F1 cs=2, F2 1RB dot35)",
        "description": "Baseline n78 20 MHz 30 kHz TDD: PUCCH Format 1 + Format 2, common=11, SR=40 ms, min_k1=4",
        "cell_cfg": _cell(_BASE_N78),
    },
    # PUCCH Format 0 (TS 38.211 §6.3.2.3, f0_and_f2)
    {
        "name": "pucch_f0_f2_base",
        "dimension": "format_0",
        "spec_ref": "TS 38.211 §6.3.2.3 (PUCCH Format 0 short 2-sym HARQ-ACK/SR + Format 2)",
        "description": "n78 30 kHz TDD PUCCH Format 0 (Set 0 & SR) + Format 2 (Set 1 & CSI)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"formats": "f0_and_f2"}}),
    },
    {
        "name": "pucch_f0_intraslot_hop",
        "dimension": "format_0",
        "spec_ref": "TS 38.211 §6.3.2.3 / TS 38.213 §9.2.1 (Format 0 intra-slot frequency hopping)",
        "description": "PUCCH Format 0 with intra-slot frequency hopping enabled between 2 symbols",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"formats": "f0_and_f2", "f0_intraslot_freq_hop": True}}),
    },
    {
        "name": "pucch_f0_common_0",
        "dimension": "format_0",
        "spec_ref": "TS 38.213 Table 9.2.1-1 row 0 (Format 0, S=12, L=2, CS {0,3}, RB_offset=0)",
        "description": "Common PUCCH resource set index 0 (Format 0, initial CS {0,3}, RB_BWP_offset=0)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"formats": "f0_and_f2", "pucch_resource_common": 0}}),
    },
    {
        "name": "pucch_f0_common_2",
        "dimension": "format_0",
        "spec_ref": "TS 38.213 Table 9.2.1-1 row 2 (Format 0, S=12, L=2, CS {0,4,8}, RB_offset=3)",
        "description": "Common PUCCH resource set index 2 (Format 0, initial CS {0,4,8}, RB_BWP_offset=3)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"formats": "f0_and_f2", "pucch_resource_common": 2}}),
    },
    {
        "name": "pucch_f0_f2_15k_fdd",
        "dimension": "format_0",
        "spec_ref": "TS 38.211 §6.3.2.3 (Format 0 + Format 2 on 15 kHz FDD)",
        "description": "Band n3 20 MHz 15 kHz FDD with PUCCH Format 0 + Format 2",
        "cell_cfg": _cell(_BASE_N3, {"pucch": {"formats": "f0_and_f2"}}),
    },
    # PUCCH Format 1 (TS 38.211 §6.3.2.4, f1_and_f2)
    {
        "name": "pucch_f1_occ_enabled",
        "dimension": "format_1",
        "spec_ref": "TS 38.211 §6.3.2.4.1 (Format 1 time-domain OCC multiplexing enabled)",
        "description": "PUCCH Format 1 with time-domain orthogonal cover code (OCC) multiplexing enabled",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"f1_enable_occ": True}}),
    },
    {
        "name": "pucch_f1_cs_1",
        "dimension": "format_1",
        "spec_ref": "TS 38.211 §6.3.2.4.1 (Format 1 initialCyclicShift density = 1 CS/RB)",
        "description": "PUCCH Format 1 with 1 cyclic shift per PRB (no CS multiplexing, small cell pool)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {**_SMALL_POOL, "f1_nof_cyclic_shifts": 1}}),
    },
    {
        "name": "pucch_f1_cs_6",
        "dimension": "format_1",
        "spec_ref": "TS 38.211 §6.3.2.4.1 (Format 1 cyclic shifts = 6 CS/RB, step 2)",
        "description": "PUCCH Format 1 with 6 cyclic shifts per PRB (step = 2)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"f1_nof_cyclic_shifts": 6}}),
    },
    {
        "name": "pucch_f1_cs_12",
        "dimension": "format_1",
        "spec_ref": "TS 38.211 §6.3.2.4.1 (Format 1 cyclic shifts = 12 CS/RB, step 1)",
        "description": "PUCCH Format 1 with maximum 12 cyclic shifts per PRB (step = 1)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"f1_nof_cyclic_shifts": 12}}),
    },
    {
        "name": "pucch_f1_intraslot_hop",
        "dimension": "format_1",
        "spec_ref": "TS 38.211 §6.3.2.4 / TS 38.213 §9.2.1 (Format 1 intra-slot frequency hopping)",
        "description": "PUCCH Format 1 with intra-slot frequency hopping across 7+7 symbols",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"f1_intraslot_freq_hop": True}}),
    },
    {
        "name": "pucch_f1_common_3",
        "dimension": "format_1",
        "spec_ref": "TS 38.213 Table 9.2.1-1 row 3 (Format 1, S=10, L=4, CS {0,6}, RB_offset=0)",
        "description": "Common PUCCH resource set index 3 (short 4-symbol Format 1, S=10)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"pucch_resource_common": 3}}),
    },
    {
        "name": "pucch_f1_common_7",
        "dimension": "format_1",
        "spec_ref": "TS 38.213 Table 9.2.1-1 row 7 (Format 1, S=4, L=10, CS {0,6}, RB_offset=0)",
        "description": "Common PUCCH resource set index 7 (10-symbol Format 1, S=4)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"pucch_resource_common": 7}}),
    },
    {
        "name": "pucch_f1_common_15",
        "dimension": "format_1",
        "spec_ref": "TS 38.213 Table 9.2.1-1 row 15 (Format 1, S=0, L=14, CS {0,3,6,9}, RB_offset=floor(N/4))",
        "description": "Common PUCCH resource set index 15 (14-symbol Format 1, RB_BWP_offset=floor(N_BWP/4))",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"pucch_resource_common": 15}}),
    },
    # PUCCH Format 2 (TS 38.211 §6.3.2.5, f1_and_f2)
    {
        "name": "pucch_f2_2rb",
        "dimension": "format_2",
        "spec_ref": "TS 38.211 §6.3.2.5 (Format 2 multi-RB allocation, nrofPRBs=2)",
        "description": "PUCCH Format 2 with 2 PRBs (f2_max_nof_rbs=2)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"f2_max_nof_rbs": 2}}),
    },
    {
        "name": "pucch_f2_4rb",
        "dimension": "format_2",
        "spec_ref": "TS 38.211 §6.3.2.5 (Format 2 wide multi-RB allocation, nrofPRBs=4)",
        "description": "PUCCH Format 2 with 4 PRBs (f2_max_nof_rbs=4, small cell pool)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {**_SMALL_POOL, "f2_max_nof_rbs": 4}}),
    },
    {
        "name": "pucch_f2_payload_24",
        "dimension": "format_2",
        "spec_ref": "TS 38.213 §9.2.5.2 (Format 2 max UCI payload 24 bits -> polar coding + multi-RB)",
        "description": "PUCCH Format 2 sized for 24-bit max UCI payload (f2_max_payload=24)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {**_SMALL_POOL, "f2_max_payload": 24}}),
    },
    {
        "name": "pucch_f2_cr_dot08",
        "dimension": "format_2",
        "spec_ref": "TS 38.213 §9.2.5.2 (Format 2 maxCodeRate = zeroDot08 with 3 PRBs)",
        "description": "PUCCH Format 2 with lowest max code rate dot08 and 3 PRBs",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {**_SMALL_POOL, "f2_max_code_rate": "dot08", "f2_max_nof_rbs": 3}}),
    },
    {
        "name": "pucch_f2_cr_dot60",
        "dimension": "format_2",
        "spec_ref": "TS 38.213 §9.2.5.2 (Format 2 maxCodeRate = zeroDot60)",
        "description": "PUCCH Format 2 with high max code rate dot60",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"f2_max_code_rate": "dot60"}}),
    },
    {
        "name": "pucch_f2_intraslot_hop",
        "dimension": "format_2",
        "spec_ref": "TS 38.211 §6.3.2.5 / TS 38.213 §9.2.1 (Format 2 intra-slot frequency hopping)",
        "description": "PUCCH Format 2 with intra-slot frequency hopping enabled between 2 symbols",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"f2_intraslot_freq_hop": True}}),
    },
    # PUCCH Format 3 (TS 38.211 §6.3.2.6, f1_and_f3)
    {
        "name": "pucch_f3_base",
        "dimension": "format_3",
        "spec_ref": "TS 38.211 §6.3.2.6 (PUCCH Format 3 DFT-s-OFDM QPSK, 1 RB, 14 sym)",
        "description": "n78 30 kHz TDD PUCCH Format 1 + Format 3 (1 PRB, QPSK, 14 symbols)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {**_SMALL_POOL, "formats": "f1_and_f3"}}),
    },
    {
        "name": "pucch_f3_2rb",
        "dimension": "format_3",
        "spec_ref": "TS 38.211 §6.3.2.6 (Format 3 multi-RB DFT-s-OFDM, nrofPRBs=2)",
        "description": "PUCCH Format 3 with 2 PRBs (f3_max_nof_rbs=2)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {**_SMALL_POOL, "formats": "f1_and_f3", "f3_max_nof_rbs": 2}}),
    },
    {
        "name": "pucch_f3_4rb",
        "dimension": "format_3",
        "spec_ref": "TS 38.211 §6.3.2.6 (Format 3 multi-RB DFT-s-OFDM, nrofPRBs=4)",
        "description": "PUCCH Format 3 with 4 PRBs (f3_max_nof_rbs=4, resource_set_size=2)",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "resource_set_size": 2, "formats": "f1_and_f3", "f3_max_nof_rbs": 4},
        }),
    },
    {
        "name": "pucch_f3_intraslot_hop",
        "dimension": "format_3",
        "spec_ref": "TS 38.211 §6.3.2.6 / §6.4.1.3.3 (Format 3 intra-slot frequency hopping)",
        "description": "PUCCH Format 3 with intra-slot frequency hopping enabled",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f3", "f3_intraslot_freq_hop": True},
        }),
    },
    {
        "name": "pucch_f3_add_dmrs",
        "dimension": "format_3",
        "spec_ref": "TS 38.211 Table 6.4.1.3.3.2-1 (Format 3 additionalDMRS = true, 4 DMRS symbols)",
        "description": "PUCCH Format 3 with additional DMRS enabled (4 DMRS symbols per 14-sym slot)",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f3", "f3_additional_dmrs": True},
        }),
    },
    {
        "name": "pucch_f3_pi2bpsk",
        "dimension": "format_3",
        "spec_ref": "TS 38.211 §6.3.2.6.1 (Format 3 pi/2-BPSK modulation)",
        "description": "PUCCH Format 3 with pi/2-BPSK modulation enabled (f3_pi2_bpsk=true)",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f3", "f3_pi2_bpsk": True},
        }),
    },
    {
        "name": "pucch_f3_15k_fdd",
        "dimension": "format_3",
        "spec_ref": "TS 38.211 §6.3.2.6 (Format 1 + Format 3 on 15 kHz FDD)",
        "description": "Band n3 20 MHz 15 kHz FDD with PUCCH Format 1 + Format 3",
        "cell_cfg": _cell(_BASE_N3, {"pucch": {**_SMALL_POOL, "formats": "f1_and_f3"}}),
    },
    # PUCCH Format 4 (TS 38.211 §6.3.2.6, f1_and_f4)
    {
        "name": "pucch_f4_occ_len2",
        "dimension": "format_4",
        "spec_ref": "TS 38.211 §6.3.2.6.3 Table 6.3.2.6.3-1 (Format 4 pre-DFT OCC length N_SF=2)",
        "description": "n78 30 kHz TDD PUCCH Format 1 + Format 4 with OCC length 2 (QPSK, 14 sym)",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f4", "f4_occ_length": 2},
        }),
    },
    {
        "name": "pucch_f4_occ_len4",
        "dimension": "format_4",
        "spec_ref": "TS 38.211 §6.3.2.6.3 Table 6.3.2.6.3-2 (Format 4 pre-DFT OCC length N_SF=4)",
        "description": "PUCCH Format 4 with pre-DFT OCC length 4 (f4_occ_length=4)",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f4", "f4_occ_length": 4},
        }),
    },
    {
        "name": "pucch_f4_intraslot_hop",
        "dimension": "format_4",
        "spec_ref": "TS 38.211 §6.3.2.6 / §6.4.1.3.3 (Format 4 intra-slot frequency hopping)",
        "description": "PUCCH Format 4 with intra-slot frequency hopping enabled",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f4", "f4_intraslot_freq_hop": True},
        }),
    },
    {
        "name": "pucch_f4_add_dmrs",
        "dimension": "format_4",
        "spec_ref": "TS 38.211 Table 6.4.1.3.3.2-1 (Format 4 additionalDMRS = true, 4 DMRS symbols)",
        "description": "PUCCH Format 4 with additional DMRS enabled",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f4", "f4_additional_dmrs": True},
        }),
    },
    {
        "name": "pucch_f4_pi2bpsk",
        "dimension": "format_4",
        "spec_ref": "TS 38.211 §6.3.2.6.1 (Format 4 pi/2-BPSK modulation)",
        "description": "PUCCH Format 4 with pi/2-BPSK modulation enabled (f4_pi2_bpsk=true)",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f4", "f4_pi2_bpsk": True},
        }),
    },
    {
        "name": "pucch_f4_15k_fdd",
        "dimension": "format_4",
        "spec_ref": "TS 38.211 §6.3.2.6 (Format 1 + Format 4 on 15 kHz FDD)",
        "description": "Band n3 20 MHz 15 kHz FDD with PUCCH Format 1 + Format 4",
        "cell_cfg": _cell(_BASE_N3, {"pucch": {**_SMALL_POOL, "formats": "f1_and_f4"}}),
    },
    # SRS-shortened 12-symbol long PUCCH (TS 38.213 §9.2.1 + SRS coexistence)
    {
        "name": "pucch_f1_f2_srs_12sym",
        "dimension": "srs_coexistence",
        "spec_ref": "TS 38.211 §6.3.2.4 (Format 1 shortened to 12 symbols by 2-symbol periodic SRS)",
        "description": "Periodic SRS (2 symbols) shortening dedicated PUCCH Format 1 from 14 to 12 symbols",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f2"},
            "srs": {"type_enabled": "periodic", "max_nof_sym_per_slot": 2},
        }),
    },
    {
        "name": "pucch_f1_f3_srs_12sym",
        "dimension": "srs_coexistence",
        "spec_ref": "TS 38.211 §6.3.2.6 (Format 1 & Format 3 shortened to 12 symbols by 2-symbol SRS)",
        "description": "Periodic SRS (2 symbols) shortening dedicated PUCCH Format 1 & Format 3 to 12 symbols",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {**_SMALL_POOL, "formats": "f1_and_f3"},
            "srs": {"type_enabled": "periodic", "max_nof_sym_per_slot": 2},
        }),
    },
    # SR periodicity & BWP-edge resource pool geometry (TS 38.213 §9.2.4)
    {
        "name": "pucch_sr_period_5ms",
        "dimension": "sr_and_pool",
        "spec_ref": "TS 38.331 SchedulingRequestResourceConfig (periodicity = sl10 / 5 ms at 30 kHz TDD)",
        "description": "Fast SR periodicity sr_period_ms=5.0 (10 slots, matching 5 ms TDD period)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"sr_period_ms": 5.0}}),
    },
    {
        "name": "pucch_sr_period_80ms",
        "dimension": "sr_and_pool",
        "spec_ref": "TS 38.331 SchedulingRequestResourceConfig (periodicity = sl160 / 80 ms at 30 kHz)",
        "description": "Long SR periodicity sr_period_ms=80.0 (160 slots at 30 kHz TDD)",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"sr_period_ms": 80.0}}),
    },
    {
        "name": "pucch_sr_period_2ms_15k_fdd",
        "dimension": "sr_and_pool",
        "spec_ref": "TS 38.331 SchedulingRequestResourceConfig (periodicity = sl2 / 2 ms at 15 kHz FDD)",
        "description": "Fast FDD SR periodicity sr_period_ms=2.0 (2 slots at 15 kHz FDD)",
        "cell_cfg": _cell(_BASE_N3, {"pucch": {"sr_period_ms": 2.0}}),
    },
    {
        "name": "pucch_res_set_8_edge2",
        "dimension": "sr_and_pool",
        "spec_ref": "TS 38.213 §9.2.1 (8-resource PUCCH Resource Sets with 2-PRB BWP edge offset)",
        "description": "Maximum 8 resources per HARQ-ACK set shifted 2 PRBs inward from BWP edges",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"resource_set_size": 8, "nof_edge_prbs": 2}}),
    },
    # HARQ-ACK timing min_k1 (TS 38.213 §9.2.3)
    {
        "name": "pucch_min_k1_2_30k_tdd",
        "dimension": "timing_k1",
        "spec_ref": "TS 38.213 §9.2.3 (reduced PDSCH-to-HARQ-ACK slot offset min_k1=2 on 30 kHz TDD)",
        "description": "Reduced HARQ-ACK timing min_k1=2 (with pusch.min_k2=2) on n78 30 kHz TDD",
        "cell_cfg": _cell(_BASE_N78, {"pucch": {"min_k1": 2}, "pusch": {"min_k2": 2}}),
    },
    {
        "name": "pucch_min_k1_1_15k_fdd",
        "dimension": "timing_k1",
        "spec_ref": "TS 38.213 §9.2.3 (minimum PDSCH-to-HARQ-ACK slot offset min_k1=1 on 15 kHz FDD)",
        "description": "Minimum HARQ-ACK timing min_k1=1 (with pusch.min_k2=1) on n3 15 kHz FDD",
        "cell_cfg": _cell(_BASE_N3, {"pucch": {"min_k1": 1}, "pusch": {"min_k2": 1}}),
    },
    # Multi-slot PUCCH HARQ-ACK repetitions (TS 38.213 §9.2.6)
    {
        "name": "pucch_rep2_f1_f2",
        "dimension": "repetition",
        "spec_ref": "TS 38.213 §9.2.6 (nrofSlots=n2 forced HARQ-ACK PUCCH repetition on f1_and_f2)",
        "description": "Forced 2-slot HARQ-ACK PUCCH repetition (threshold 60 dB, factors [2,2,2,2]) on f1_and_f2",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {
                **_SMALL_POOL,
                "formats": "f1_and_f2",
                "repetition_sinr_thresholds": [60.0],
                "repetition_factors": [2, 2, 2, 2],
            },
        }),
    },
    {
        "name": "pucch_rep4_f1_f3",
        "dimension": "repetition",
        "spec_ref": "TS 38.213 §9.2.6 (nrofSlots=n2/n4 forced HARQ-ACK PUCCH repetition on f1_and_f3)",
        "description": "Forced up to 4-slot HARQ-ACK PUCCH repetition (thresholds [60,50], factors [1,2,4,4]) on f1_and_f3",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {
                **_SMALL_POOL,
                "formats": "f1_and_f3",
                "repetition_sinr_thresholds": [60.0, 50.0],
                "repetition_factors": [1, 2, 4, 4],
            },
        }),
    },
    {
        "name": "pucch_rep2_f1_f4",
        "dimension": "repetition",
        "spec_ref": "TS 38.213 §9.2.6 (nrofSlots=n2 forced HARQ-ACK PUCCH repetition on f1_and_f4)",
        "description": "Forced 2-slot HARQ-ACK PUCCH repetition (threshold 60 dB, factors [1,2,2,2]) on f1_and_f4",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {
                **_SMALL_POOL,
                "formats": "f1_and_f4",
                "repetition_sinr_thresholds": [60.0],
                "repetition_factors": [1, 2, 2, 2],
            },
        }),
    },
    # PUCCH Power Control (TS 38.213 §7.2.1)
    {
        "name": "pucch_pw_ctrl_cl_p0_neg80",
        "dimension": "power_control",
        "spec_ref": "TS 38.213 §7.2.1 (closed-loop PUCCH TPC + p0_nominal=-80 dBm + target SINR)",
        "description": "Closed-loop PUCCH power control enabled with p0_nominal=-80 dBm and target_sinr_f2=10 dB",
        "cell_cfg": _cell(_BASE_N78, {
            "pucch": {
                "enable_cl_loop_pw_control": True,
                "p0_nominal": -80,
                "target_sinr_f2": 10.0,
            },
        }),
    },
]


# --- 3GPP PUCCH cases OCUDU itself cannot run --------------------------------

OCUDU_UNSUPPORTED = [
    {
        "name": "pucch_formats_f0_and_f3_or_f4",
        "dimension": "format_combinations",
        "spec_ref": "TS 38.213 §9.2.1 (PUCCH Set 0 Format 0 paired with Set 1 Format 3 or Format 4)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1359-1374",
        "reason": "OCUDU CLI11 only permits {f0_and_f2, f1_and_f2, f1_and_f3, f1_and_f4}; combining short Format 0 with long Format 3 or Format 4 is rejected.",
    },
    {
        "name": "pucch_group_and_sequence_hopping",
        "dimension": "sequence_hopping",
        "spec_ref": "TS 38.211 §6.3.2.2.1 (pucch-GroupHopping = enable/disable and hoppingId)",
        "ocudu_ref": "lib/scheduler/config/ran_cell_config_helper.cpp:254",
        "reason": "OCUDU hardcodes pucch_cfg_common->group_hopping = pucch_group_hopping::NEITHER and exposes neither group/sequence hopping nor hoppingId.",
    },
    {
        "name": "pucch_semistatic_harq_ack_codebook",
        "dimension": "harq_codebook",
        "spec_ref": "TS 38.213 §9.1.2 (Type-1 semi-static HARQ-ACK codebook)",
        "ocudu_ref": "lib/scheduler/config/ue_configuration.cpp:162",
        "reason": "OCUDU hardcodes pdsch_harq_ack_cb to dynamic (Type-2) and does not expose semi-static Type-1 HARQ-ACK codebook configuration.",
    },
    {
        "name": "pucch_custom_nrof_symbols_and_start_sym",
        "dimension": "time_domain",
        "spec_ref": "TS 38.211 Table 6.3.2.1-1 (1-sym F0/F2, arbitrary 4..13-sym F1/F3/F4 & startingSymbolIndex)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:980,995,1019,1040,1070",
        "reason": "OCUDU fixes F0/F2 to 2 symbols and F1/F3/F4 to all non-SRS UL symbols (14 or 14-N_SRS); 1-symbol F0/F2 and arbitrary 4..13-symbol dedicated allocations are not configurable.",
    },
    {
        "name": "pucch_interslot_freq_hopping",
        "dimension": "frequency_hopping",
        "spec_ref": "TS 38.213 §9.2.6 (interslotFrequencyHopping for multi-slot PUCCH F1/F3/F4)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1388-1484",
        "reason": "OCUDU only exposes intra-slot frequency hopping (f*_intraslot_freq_hop) and has no inter-slot frequency hopping knob for repeated PUCCH.",
    },
    {
        "name": "pucch_resource_sets_2_and_3",
        "dimension": "resource_sets",
        "spec_ref": "TS 38.213 §9.2.1 (PUCCH Resource Sets 2 and 3 for UCI payloads > N_2 / > N_3)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:945-946",
        "reason": "OCUDU only generates 2 HARQ-ACK PUCCH Resource Sets per UE (Set 0 for <=2 bits, Set 1 for >2 bits); Sets 2 and 3 are not supported.",
    },
    {
        "name": "pucch_mixed_common_vs_dedicated_format",
        "dimension": "common_set",
        "spec_ref": "TS 38.213 Table 9.2.1-1 (independent pucch-ResourceCommon vs dedicated Set 0 format)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:955-967",
        "reason": "OCUDU restricts pucch_resource_common to {0..2} when Set 0 is Format 0 and {3..15} when Set 0 is Format 1; mixed common/dedicated formats are rejected.",
    },
    {
        "name": "pucch_simultaneous_harq_csi_and_pusch",
        "dimension": "uci_multiplexing",
        "spec_ref": "TS 38.213 §9.2.5 (simultaneousHARQ-ACK-CSI toggle & simultaneousPUCCH-PUSCH)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1318-1551",
        "reason": "OCUDU does not expose toggles for disabling simultaneousHARQ-ACK-CSI or enabling simultaneous PUCCH+PUSCH transmission.",
    },
    {
        "name": "pucch_custom_k1_list_and_non_numerical_k1",
        "dimension": "timing_k1",
        "spec_ref": "TS 38.213 §9.2.3 (explicit dl-DataToUL-ACK list, K1=0, K1>7, Rel-16 non-numerical K1)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config.h:549-552",
        "reason": "OCUDU auto-derives dl-DataToUL-ACK from min_k1 in [1..7] (fallback scheduler caps max K1=7) and does not support K1=0, explicit K1 tables, or non-numerical K1.",
    },
    {
        "name": "pucch_multi_csi_and_subslot_pucch",
        "dimension": "rel16_enhancements",
        "spec_ref": "TS 38.213 §9.2.5 / §9.2.3 (multi-CSI-PUCCH-ResourceList & Rel-16 sub-slot PUCCH)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1318-1551",
        "reason": "OCUDU has no configuration for multi-CSI-PUCCH-ResourceList or Rel-16 sub-slot (2-symbol/7-symbol) PUCCH for URLLC.",
    },
    {
        "name": "pucch_f4_occ_disable_knob",
        "dimension": "format_4",
        "spec_ref": "TS 38.211 §6.3.2.6.3 (PUCCH Format 4 OCC multiplexing across UEs on same PRB)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_translators.cpp:1269-1276",
        "reason": "OCUDU parses --f4_enable_occ in CLI11 but does not pass it into pucch_f4_params; only f4_occ_length {2, 4} is wired to the scheduler.",
    },
]


def build_plan(case):
    """Derive sample rate, PRB count and antenna counts for a PUCCH conformance case."""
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


def run_pucch_case(case, out_dir, duration, core=False, payload_duration=3.0,
                   container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "state": "SKIP", "reason": plan["error"],
            "checks": {}, "milestones": {}, "derived": None, "cell": None, "exit_codes": [],
        }
    row = {"name": case["name"], "files": ["pucch_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    return phy_checks.apply(res, case, out_dir, "pucch")


def report(verdicts, out_dir):
    lines = [
        "# PUCCH Conformance Suite Report",
        "",
        "## Runnable PUCCH Test Cases",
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
        f"## 3GPP PUCCH Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "pucch_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:32s} {matrix._detail(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported PUCCH cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated PUCCH case names")
    parser.add_argument("--dimension", default="", help="filter by PUCCH dimension")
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
                        help="list all runnable and OCUDU-unsupported PUCCH cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable PUCCH Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:32s} [{case['dimension']:16s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP PUCCH Cases ({len(OCUDU_UNSUPPORTED)}) ===")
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
        print("no PUCCH case selected", file=sys.stderr)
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
            item = run_pucch_case(case, out_dir, opts.duration, core=opts.core,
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
