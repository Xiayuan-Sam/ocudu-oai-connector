#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""3GPP SRS conformance test suite using OCUDU gNB as reference against OAI nrUE.

Covers every 3GPP SRS dimension supported by the pinned OCUDU snapshot
(disabled vs periodic vs aperiodic SRS across TDD 30 kHz & FDD 15 kHz,
transmission comb sizes n2 & n4, symbol counts 1/2/4 and slot reservations
1..6, periodicities 2..320 ms, bandwidth c_srs 0..28 & frequency-domain shifts,
2-port UL MIMO SRS, cyclic-shift & sequence-ID reuse factors, and SRS open-loop
power target p0), and records 3GPP SRS features that OCUDU cannot run.
"""

import argparse
import fcntl
import json
import math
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
OUT = ROOT.parent / "results/srs"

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

_MIMO_2x2 = {"nof_antennas_dl": 2, "nof_antennas_ul": 2}
_SMALL_PUCCH = {
    "nof_cell_res_set_configs": 1,
    "resource_set_size": 4,
    "nof_cell_sr_res": 2,
    "nof_cell_csi_res": 1,
}


def _cell(base, *overrides):
    return derive.merge(base, *overrides)


# --- Runnable SRS conformance cases ------------------------------------------

RUNNABLE_CASES = [
    # Baseline & Resource Types (TS 38.214 §6.2.1)
    {
        "name": "srs_disabled_baseline",
        "dimension": "baseline",
        "spec_ref": "TS 38.331 SRS-Config default (type_enabled=disabled, no active SRS transmission)",
        "description": "Baseline n78 20 MHz 30 kHz TDD with SRS disabled",
        "cell_cfg": _cell(_BASE_N78),
    },
    {
        "name": "srs_periodic_baseline",
        "dimension": "resource_type",
        "spec_ref": "TS 38.211 §6.4.1.4 / TS 38.214 §6.2.1 (periodic SRS, 1 sym, comb2, 40 ms, TDD 30 kHz)",
        "description": "n78 30 kHz TDD periodic SRS baseline (comb2, 1 sym, max_sym=2, 40 ms, auto c_srs=48 RB)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic"}}),
    },
    {
        "name": "srs_periodic_fdd_15k",
        "dimension": "resource_type",
        "spec_ref": "TS 38.211 §6.4.1.4 (periodic SRS on 15 kHz FDD)",
        "description": "n3 20 MHz 15 kHz FDD periodic SRS (comb2, 1 sym, 40 ms)",
        "cell_cfg": _cell(_BASE_N3, {"srs": {"type_enabled": "periodic"}}),
    },
    {
        "name": "srs_aperiodic_tdd_30k",
        "dimension": "resource_type",
        "spec_ref": "TS 38.214 §6.2.1 (aperiodic SRS triggered via DCI SRS request, TDD 30 kHz)",
        "description": "n78 30 kHz TDD aperiodic SRS (prohibit time 40 ms, trigger=1, slot_offset=7)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "aperiodic"}}),
    },
    {
        "name": "srs_aperiodic_fdd_15k",
        "dimension": "resource_type",
        "spec_ref": "TS 38.214 §6.2.1 (aperiodic SRS triggered via DCI SRS request, FDD 15 kHz)",
        "description": "n3 20 MHz 15 kHz FDD aperiodic SRS (prohibit time 40 ms)",
        "cell_cfg": _cell(_BASE_N3, {"srs": {"type_enabled": "aperiodic"}}),
    },
    {
        "name": "srs_aperiodic_20ms_tdd",
        "dimension": "resource_type",
        "spec_ref": "TS 38.214 §6.2.1 (aperiodic SRS with minimum 20 ms prohibit time)",
        "description": "n78 30 kHz TDD aperiodic SRS with minimum 20 ms prohibit time",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "aperiodic", "period_ms": 20.0}}),
    },
    # Transmission Comb Size (TS 38.211 §6.4.1.4.3, K_TC in {2, 4})
    {
        "name": "srs_comb4_periodic_tdd",
        "dimension": "tx_comb",
        "spec_ref": "TS 38.211 §6.4.1.4.3 (transmissionComb = n4 periodic SRS on TDD 30 kHz)",
        "description": "n78 30 kHz TDD periodic SRS with transmission comb n4 (12 cyclic shifts)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "tx_comb": 4}}),
    },
    {
        "name": "srs_comb4_periodic_fdd",
        "dimension": "tx_comb",
        "spec_ref": "TS 38.211 §6.4.1.4.3 (transmissionComb = n4 periodic SRS on FDD 15 kHz)",
        "description": "n3 15 kHz FDD periodic SRS with transmission comb n4",
        "cell_cfg": _cell(_BASE_N3, {"srs": {"type_enabled": "periodic", "tx_comb": 4}}),
    },
    {
        "name": "srs_comb4_aperiodic_tdd",
        "dimension": "tx_comb",
        "spec_ref": "TS 38.211 §6.4.1.4.3 (transmissionComb = n4 aperiodic SRS on TDD 30 kHz)",
        "description": "n78 30 kHz TDD aperiodic SRS with transmission comb n4",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "aperiodic", "tx_comb": 4}}),
    },
    {
        "name": "srs_comb4_2sym_tdd",
        "dimension": "tx_comb",
        "spec_ref": "TS 38.211 §6.4.1.4.3 (transmissionComb = n4 with 2 OFDM symbols)",
        "description": "n78 30 kHz TDD periodic SRS comb n4 with 2 symbols per resource (symbols 12..13)",
        "cell_cfg": _cell(_BASE_N78, {
            "srs": {"type_enabled": "periodic", "tx_comb": 4, "nof_sym_per_resource": 2, "max_nof_sym_per_slot": 2},
        }),
    },
    # Time-Domain Symbols (TS 38.211 Table 6.4.1.4.1-1, N_symb in {1, 2, 4} & max_nof_sym_per_slot 1..6)
    {
        "name": "srs_1sym_max1_tdd",
        "dimension": "time_symbols",
        "spec_ref": "TS 38.211 §6.4.1.4.1 (1 SRS symbol at symbol 13, max_nof_sym_per_slot=1)",
        "description": "Periodic SRS occupying only the last symbol (symbol 13, max_nof_sym_per_slot=1)",
        "cell_cfg": _cell(_BASE_N78, {
            "srs": {"type_enabled": "periodic", "nof_sym_per_resource": 1, "max_nof_sym_per_slot": 1},
        }),
    },
    {
        "name": "srs_2sym_max2_tdd",
        "dimension": "time_symbols",
        "spec_ref": "TS 38.211 §6.4.1.4.1 (2-symbol SRS resource at symbols 12..13)",
        "description": "Periodic 2-symbol SRS resource (nof_sym_per_resource=2, max_nof_sym_per_slot=2)",
        "cell_cfg": _cell(_BASE_N78, {
            "srs": {"type_enabled": "periodic", "nof_sym_per_resource": 2, "max_nof_sym_per_slot": 2},
        }),
    },
    {
        "name": "srs_4sym_max4_tdd",
        "dimension": "time_symbols",
        "spec_ref": "TS 38.211 §6.4.1.4.1 (4-symbol SRS resource at symbols 10..13)",
        "description": "Periodic 4-symbol SRS resource (nof_sym_per_resource=4, max_nof_sym_per_slot=4)",
        "cell_cfg": _cell(_BASE_N78, {
            "srs": {"type_enabled": "periodic", "nof_sym_per_resource": 4, "max_nof_sym_per_slot": 4},
            "pucch": _SMALL_PUCCH,
        }),
    },
    {
        "name": "srs_1sym_max6_tdd",
        "dimension": "time_symbols",
        "spec_ref": "TS 38.211 §6.4.1.4.1 (max 6-symbol SRS region at slot end, PUCCH/PUSCH shortened to 8 sym)",
        "description": "Periodic 1-symbol SRS with max 6 symbols reserved per UL slot (symbols 8..13)",
        "cell_cfg": _cell(_BASE_N78, {
            "srs": {"type_enabled": "periodic", "nof_sym_per_resource": 1, "max_nof_sym_per_slot": 6},
            "pucch": _SMALL_PUCCH,
        }),
    },
    {
        "name": "srs_2sym_aperiodic_tdd",
        "dimension": "time_symbols",
        "spec_ref": "TS 38.211 §6.4.1.4.1 (aperiodic 2-symbol SRS resource)",
        "description": "Aperiodic 2-symbol SRS resource (nof_sym_per_resource=2, max_nof_sym_per_slot=2)",
        "cell_cfg": _cell(_BASE_N78, {
            "srs": {"type_enabled": "aperiodic", "nof_sym_per_resource": 2, "max_nof_sym_per_slot": 2},
        }),
    },
    {
        "name": "srs_4sym_periodic_fdd",
        "dimension": "time_symbols",
        "spec_ref": "TS 38.211 §6.4.1.4.1 (4-symbol periodic SRS on 15 kHz FDD)",
        "description": "n3 15 kHz FDD periodic 4-symbol SRS resource (symbols 10..13)",
        "cell_cfg": _cell(_BASE_N3, {
            "srs": {"type_enabled": "periodic", "nof_sym_per_resource": 4, "max_nof_sym_per_slot": 4},
        }),
    },
    # SRS Periodicity (TS 38.331 SRS-PeriodicityAndOffset)
    {
        "name": "srs_period_5ms_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 SRS-PeriodicityAndOffset (sl10 / 5 ms at 30 kHz TDD = 1 TDD period)",
        "description": "Fast periodic SRS period_ms=5.0 (10 slots at 30 kHz TDD)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "period_ms": 5.0}}),
    },
    {
        "name": "srs_period_10ms_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 SRS-PeriodicityAndOffset (sl20 / 10 ms at 30 kHz TDD)",
        "description": "Periodic SRS period_ms=10.0 (20 slots at 30 kHz TDD)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "period_ms": 10.0}}),
    },
    {
        "name": "srs_period_80ms_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 SRS-PeriodicityAndOffset (sl160 / 80 ms at 30 kHz TDD)",
        "description": "Periodic SRS period_ms=80.0 (160 slots at 30 kHz TDD)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "period_ms": 80.0}}),
    },
    {
        "name": "srs_period_320ms_tdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 SRS-PeriodicityAndOffset (sl640 / 320 ms at 30 kHz TDD)",
        "description": "Sparse periodic SRS period_ms=320.0 (640 slots at 30 kHz TDD)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "period_ms": 320.0}}),
    },
    {
        "name": "srs_period_2ms_fdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 SRS-PeriodicityAndOffset (sl2 / 2 ms at 15 kHz FDD)",
        "description": "Very fast FDD periodic SRS period_ms=2.0 (every 2 slots at 15 kHz)",
        "cell_cfg": _cell(_BASE_N3, {"srs": {"type_enabled": "periodic", "period_ms": 2.0}}),
    },
    {
        "name": "srs_period_160ms_fdd",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 SRS-PeriodicityAndOffset (sl160 / 160 ms at 15 kHz FDD)",
        "description": "Long FDD periodic SRS period_ms=160.0 (160 slots at 15 kHz)",
        "cell_cfg": _cell(_BASE_N3, {"srs": {"type_enabled": "periodic", "period_ms": 160.0}}),
    },
    # Bandwidth C_SRS & Frequency-Domain Shift (TS 38.211 Table 6.4.1.4.3-1)
    {
        "name": "srs_csrs_0_4rb",
        "dimension": "bw_and_shift",
        "spec_ref": "TS 38.211 Table 6.4.1.4.3-1 (C_SRS=0 -> m_SRS,0=4 PRBs, shift=0)",
        "description": "Narrowest 4-PRB SRS bandwidth (c_srs=0, freq_domain_shift=0)",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "c_srs": 0, "freq_domain_shift": 0}}),
    },
    {
        "name": "srs_csrs_4_16rb_shift16",
        "dimension": "bw_and_shift",
        "spec_ref": "TS 38.211 Table 6.4.1.4.3-1 (C_SRS=4 -> m_SRS,0=16 PRBs, freq_domain_shift=16)",
        "description": "Mid-BWP 16-PRB SRS (c_srs=4, freq_domain_shift=16 -> PRBs [16..32))",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "c_srs": 4, "freq_domain_shift": 16}}),
    },
    {
        "name": "srs_csrs_8_28rb_shift10",
        "dimension": "bw_and_shift",
        "spec_ref": "TS 38.211 Table 6.4.1.4.3-1 (C_SRS=8 -> m_SRS,0=28 PRBs, freq_domain_shift=10)",
        "description": "28-PRB SRS shifted inward (c_srs=8, freq_domain_shift=10 -> PRBs [10..38))",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "c_srs": 8, "freq_domain_shift": 10}}),
    },
    {
        "name": "srs_csrs_12_48rb_shift2",
        "dimension": "bw_and_shift",
        "spec_ref": "TS 38.211 Table 6.4.1.4.3-1 (C_SRS=12 -> m_SRS,0=48 PRBs, freq_domain_shift=2)",
        "description": "Near-full-BWP 48-PRB SRS shifted +2 PRBs (c_srs=12, freq_domain_shift=2 -> PRBs [2..50))",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "c_srs": 12, "freq_domain_shift": 2}}),
    },
    {
        "name": "srs_csrs_23_96rb_fdd",
        "dimension": "bw_and_shift",
        "spec_ref": "TS 38.211 Table 6.4.1.4.3-1 (C_SRS=23 -> m_SRS,0=96 PRBs on 106-PRB FDD BWP)",
        "description": "Wide 96-PRB SRS on n3 20 MHz 15 kHz FDD (c_srs=23, freq_domain_shift=5 -> PRBs [5..101))",
        "cell_cfg": _cell(_BASE_N3, {"srs": {"type_enabled": "periodic", "c_srs": 23, "freq_domain_shift": 5}}),
    },
    # Multi-Port UL SRS (2T2R UL MIMO, TS 38.211 §6.4.1.4.2)
    {
        "name": "srs_2port_comb2_periodic",
        "dimension": "multi_port",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (2-port periodic SRS, comb2, orthogonal cyclic shifts)",
        "description": "n78 2T2R TDD periodic 2-port SRS with comb n2",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {"srs": {"type_enabled": "periodic", "tx_comb": 2}}),
    },
    {
        "name": "srs_2port_comb4_periodic",
        "dimension": "multi_port",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (2-port periodic SRS, comb4, orthogonal cyclic shifts)",
        "description": "n78 2T2R TDD periodic 2-port SRS with comb n4",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {"srs": {"type_enabled": "periodic", "tx_comb": 4}}),
    },
    {
        "name": "srs_2port_comb2_aperiodic",
        "dimension": "multi_port",
        "spec_ref": "TS 38.211 §6.4.1.4.2 / TS 38.214 §6.2.1 (2-port aperiodic SRS, comb2)",
        "description": "n78 2T2R TDD aperiodic 2-port SRS with comb n2",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {"srs": {"type_enabled": "aperiodic", "tx_comb": 2}}),
    },
    {
        "name": "srs_2port_2sym_periodic",
        "dimension": "multi_port",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (2-port periodic 2-symbol SRS)",
        "description": "n78 2T2R TDD periodic 2-port 2-symbol SRS (symbols 12..13)",
        "cell_cfg": _cell(_BASE_N78, _MIMO_2x2, {
            "srs": {"type_enabled": "periodic", "nof_sym_per_resource": 2, "max_nof_sym_per_slot": 2},
        }),
    },
    # Cyclic Shift Reuse, Sequence ID Reuse & Power Control p0 (TS 38.213 §7.3.1)
    {
        "name": "srs_cs_reuse_4_comb2",
        "dimension": "reuse_and_power",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (comb2 cyclic shift pool reuse factor 4)",
        "description": "Periodic SRS comb n2 with cyclic_shift_reuse=4",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "tx_comb": 2, "cyclic_shift_reuse": 4}}),
    },
    {
        "name": "srs_cs_reuse_6_comb4",
        "dimension": "reuse_and_power",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (comb4 cyclic shift pool reuse factor 6)",
        "description": "Periodic SRS comb n4 with cyclic_shift_reuse=6",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "tx_comb": 4, "cyclic_shift_reuse": 6}}),
    },
    {
        "name": "srs_seq_id_reuse_15_pci5",
        "dimension": "reuse_and_power",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (sequenceId derived from PCI=5 with sequence_id_reuse=15)",
        "description": "Periodic SRS with PCI=5 and sequence_id_reuse=15",
        "cell_cfg": _cell(_BASE_N78, {"pci": 5, "srs": {"type_enabled": "periodic", "sequence_id_reuse": 15}}),
    },
    {
        "name": "srs_p0_neg60",
        "dimension": "reuse_and_power",
        "spec_ref": "TS 38.213 §7.3.1 (SRS open-loop power target p0 = -60 dBm)",
        "description": "Periodic SRS with elevated open-loop power target p0=-60 dBm",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "p0": -60}}),
    },
    {
        "name": "srs_p0_neg100",
        "dimension": "reuse_and_power",
        "spec_ref": "TS 38.213 §7.3.1 (SRS open-loop power target p0 = -100 dBm)",
        "description": "Periodic SRS with reduced open-loop power target p0=-100 dBm",
        "cell_cfg": _cell(_BASE_N78, {"srs": {"type_enabled": "periodic", "p0": -100}}),
    },
]


# --- 3GPP SRS cases OCUDU itself cannot run ----------------------------------

OCUDU_UNSUPPORTED = [
    {
        "name": "srs_semi_persistent_type",
        "dimension": "resource_type",
        "spec_ref": "TS 38.214 §6.2.1 (semiPersistent SRS activated/deactivated by MAC-CE)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1555-1557",
        "reason": "OCUDU CLI11 only allows type_enabled in {disabled, periodic, aperiodic}; semi-persistent SRS is not supported.",
    },
    {
        "name": "srs_usage_non_codebook_beam_antenna_switching",
        "dimension": "usage",
        "spec_ref": "TS 38.331 SRS-ResourceSet usage (nonCodebook, beamManagement, antennaSwitching)",
        "ocudu_ref": "lib/scheduler/config/serving_cell_config_validator.cpp:166",
        "reason": "OCUDU explicitly enforces VERIFY(srs_res_set_usage == srs_usage::codebook); non-codebook, beam management, and antenna switching usages are rejected.",
    },
    {
        "name": "srs_frequency_hopping_bsrs_gt_0",
        "dimension": "freq_hopping",
        "spec_ref": "TS 38.211 §6.4.1.4.3 (sub-band SRS frequency hopping with B_SRS in {1,2,3}, b_hop < B_SRS)",
        "ocudu_ref": "lib/scheduler/config/serving_cell_config_validator.cpp:201-203",
        "reason": "OCUDU enforces VERIFY(srs_res.freq_hop.b_srs == 0) and hardcodes b_hop = 0 (serving_cell_config_factory.cpp:112-113); SRS frequency hopping is not supported.",
    },
    {
        "name": "srs_group_and_sequence_hopping",
        "dimension": "sequence_hopping",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (groupOrSequenceHopping = groupHopping / sequenceHopping)",
        "ocudu_ref": "lib/scheduler/config/serving_cell_config_factory.cpp:114",
        "reason": "OCUDU hardcodes grp_or_seq_hop = neither and exposes no knob for SRS group or sequence hopping.",
    },
    {
        "name": "srs_repetition_factor_gt_1",
        "dimension": "time_symbols",
        "spec_ref": "TS 38.211 §6.4.1.4.3 (SRS repetitionFactor R in {2, 4})",
        "ocudu_ref": "lib/scheduler/config/serving_cell_config_factory.cpp:102",
        "reason": "OCUDU hardcodes res_mapping.rept_factor = n1; multi-symbol SRS repetition (R=2, R=4) is not configurable.",
    },
    {
        "name": "srs_multiple_resources_and_sets",
        "dimension": "resource_sets",
        "spec_ref": "TS 38.331 SRS-Config (multiple SRS-Resources & multiple SRS-ResourceSets per UE)",
        "ocudu_ref": "lib/scheduler/config/serving_cell_config_validator.cpp:158-165",
        "reason": "OCUDU enforces srs_res_list.size() == 1 (id=0) and 1 resource per resource set.",
    },
    {
        "name": "srs_tx_comb_8_rel16",
        "dimension": "tx_comb",
        "spec_ref": "TS 38.211 §6.4.1.4.3 (Rel-16 transmissionComb = n8)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1603",
        "reason": "OCUDU CLI11 restricts tx_comb to {2, 4}; Rel-16 comb size n8 is not supported.",
    },
    {
        "name": "srs_aperiodic_prohibit_lt_20ms",
        "dimension": "periodicity",
        "spec_ref": "TS 38.214 §6.2.1 (rapid aperiodic SRS triggering faster than 20 ms)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:1167-1170",
        "reason": "OCUDU enforces a minimum prohibit time of 20 ms for aperiodic SRS.",
    },
    {
        "name": "srs_30khz_period_2560ms",
        "dimension": "periodicity",
        "spec_ref": "TS 38.331 SRS-PeriodicityAndOffset (2560 ms / sl5120 at 30 kHz)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:1162-1165",
        "reason": "OCUDU caps 30 kHz SCS SRS periodicity at 1280 ms (2560 slots), rejecting 2560 ms.",
    },
    {
        "name": "srs_custom_alpha_tpc_and_spatial_relation",
        "dimension": "power_control",
        "spec_ref": "TS 38.213 §7.3.1 / TS 38.331 (SRS alpha, srs-PowerControlAdjustmentStates, spatialRelationInfo)",
        "ocudu_ref": "apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1553-1624",
        "reason": "OCUDU only exposes p0; fractional pathloss alpha, separate SRS TPC state, and spatialRelationInfo are not configurable.",
    },
    {
        "name": "srs_explicit_comb_offset_and_cyclic_shift",
        "dimension": "tx_comb",
        "spec_ref": "TS 38.211 §6.4.1.4.2 (explicit combOffset-n2/n4 and cyclicShift-n2/n4 per UE)",
        "ocudu_ref": "lib/scheduler/config/serving_cell_config_factory.cpp:98-99",
        "reason": "OCUDU assigns tx_comb_offset=0 and tx_comb_cyclic_shift=0 for the first UE and only exposes indirect reuse factors.",
    },
    {
        "name": "srs_custom_aperiodic_slot_offset_and_trigger",
        "dimension": "resource_type",
        "spec_ref": "TS 38.331 SRS-ResourceSet (custom aperiodicSRS-ResourceTrigger 1..3 & slotOffset 1..32)",
        "ocudu_ref": "lib/scheduler/config/serving_cell_config_factory.cpp:122,139",
        "reason": "OCUDU hardcodes aperiodic_srs_res_trigger = 1 and slot_offset = 7 (validator enforces trigger == set_id + 1 and slot_offset > min_k1).",
    },
]


def build_plan(case):
    """Derive sample rate, PRB count and antenna counts for an SRS conformance case."""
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


_SRS_LINE = re.compile(
    r"\[PHY\s*\].*\bSRS:\s+.*?"
    r"t_align=([+-]?[\d.]+)ns\s+"
    r"epre=([+-]?(?:[\d.]+|nan|inf))dB\s+"
    r"rsrp=([+-]?(?:[\d.]+|nan|inf))dB\s+"
    r"noise_var=([+-]?(?:[\d.]+|nan|inf))dB"
)

SRS_MIN_VALID_RATIO = 0.80
SRS_MIN_MEDIAN_SNR_DB = 20.0
SRS_MAX_EPRE_RSRP_GAP_DB = 3.0
SRS_MAX_MEDIAN_TA_NS = 1500.0


def check_srs_detection(case, out_dir):
    """Verify gNB PHY SRS correlation energy, SNR, and timing alignment in gnb.log."""
    srs_type = (case["cell_cfg"].get("srs") or {}).get("type_enabled", "disabled")
    enabled = srs_type != "disabled"
    log_path = Path(out_dir) / "gnb.log"
    text = log_path.read_text(errors="replace") if log_path.is_file() else ""
    matches = _SRS_LINE.findall(text)
    total = len(matches)

    if not enabled:
        ok = total == 0
        summary = "SRS disabled (0 detections)" if ok else f"unexpected SRS detections ({total}) when disabled"
        return {
            "enabled": False, "total": total, "valid": 0,
            "median_snr_db": None, "median_rsrp_db": None,
            "median_epre_gap_db": None, "median_ta_ns": None,
            "ok": ok, "reason": "" if ok else summary, "summary": summary,
        }

    snrs, rsrps, gaps, tas = [], [], [], []
    for ta_s, epre_s, rsrp_s, nv_s in matches:
        ta, epre, rsrp, nv = float(ta_s), float(epre_s), float(rsrp_s), float(nv_s)
        if math.isfinite(epre) and math.isfinite(rsrp) and math.isfinite(nv) and math.isfinite(ta):
            snrs.append(rsrp - nv)
            rsrps.append(rsrp)
            gaps.append(abs(epre - rsrp))
            tas.append(abs(ta))

    valid = len(snrs)
    if valid == 0:
        reason = f"SRS not detected at gNB PHY (valid=0/{total})"
        return {
            "enabled": True, "total": total, "valid": 0,
            "median_snr_db": None, "median_rsrp_db": None,
            "median_epre_gap_db": None, "median_ta_ns": None,
            "ok": False, "reason": reason, "summary": reason,
        }

    med_snr = round(statistics.median(snrs), 1)
    med_rsrp = round(statistics.median(rsrps), 1)
    med_gap = round(statistics.median(gaps), 1)
    med_ta = round(statistics.median(tas), 1)
    valid_ratio = valid / total

    failures = []
    if valid_ratio < SRS_MIN_VALID_RATIO:
        failures.append(f"valid ratio {valid}/{total} ({valid_ratio:.0%}) < {SRS_MIN_VALID_RATIO:.0%}")
    if med_snr < SRS_MIN_MEDIAN_SNR_DB:
        failures.append(f"median SNR {med_snr:.1f} dB < {SRS_MIN_MEDIAN_SNR_DB:.1f} dB")
    if med_gap > SRS_MAX_EPRE_RSRP_GAP_DB:
        failures.append(f"median |EPRE-RSRP| {med_gap:.1f} dB > {SRS_MAX_EPRE_RSRP_GAP_DB:.1f} dB")
    if med_ta > SRS_MAX_MEDIAN_TA_NS:
        failures.append(f"median |t_align| {med_ta:.1f} ns > {SRS_MAX_MEDIAN_TA_NS:.1f} ns")

    ok = not failures
    summary = f"SRS {valid}/{total} SNR={med_snr:.1f}dB RSRP={med_rsrp:.1f}dB"
    reason = "" if ok else f"SRS correlation check failed ({'; '.join(failures)})"
    return {
        "enabled": True, "total": total, "valid": valid,
        "median_snr_db": med_snr, "median_rsrp_db": med_rsrp,
        "median_epre_gap_db": med_gap, "median_ta_ns": med_ta,
        "ok": ok, "reason": reason, "summary": summary,
    }


def apply_srs_check(res, case, out_dir):
    srs_res = check_srs_detection(case, out_dir)
    res["srs_check"] = srs_res
    res.setdefault("checks", {})["SRS detection"] = srs_res["ok"]
    if res["state"] == "PASS" and not srs_res["ok"]:
        res["state"] = "INCOMPLETE"
        res["reason"] = srs_res["reason"]
    return res


def run_srs_case(case, out_dir, duration, core=False, payload_duration=3.0,
                 container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = build_plan(case)
    if "error" in plan:
        return {
            "case": case["name"], "dimension": case["dimension"], "spec_ref": case["spec_ref"],
            "note": case["description"], "state": "SKIP", "reason": plan["error"],
            "checks": {}, "milestones": {}, "derived": None, "cell": None, "exit_codes": [],
        }
    row = {"name": case["name"], "files": ["srs_suite"], "kind": "cell", "note": case["description"]}
    res = matrix.run_cell(row, plan, out_dir, duration, core=core,
                          payload_duration=payload_duration,
                          container=container, payload_tool=payload_tool)
    res["dimension"] = case["dimension"]
    res["spec_ref"] = case["spec_ref"]
    return apply_srs_check(res, case, out_dir)


def _detail_with_srs(item):
    base = (payload.format_summary(item.get("payload"))
            if item["state"] == "PASS" and item.get("payload")
            else (item.get("reason") or "-"))
    srs_summary = (item.get("srs_check") or {}).get("summary")
    if item["state"] == "PASS" and srs_summary:
        return f"{base}; {srs_summary}" if base and base != "-" else srs_summary
    return base


def report(verdicts, out_dir):
    lines = [
        "# SRS Conformance Suite Report",
        "",
        "## Runnable SRS Test Cases",
        "",
        "| case | dimension | cell | state | detail |",
        "|---|---|---|---|---|",
    ]
    for item in verdicts:
        run = item.get("run") or {}
        cell_str = (f"n{run['band']} {run['bandwidth_mhz']}M/{run['scs_khz']}k "
                    f"{run['antennas']}") if run.get("band") else "-"
        detail = _detail_with_srs(item)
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
        f"## 3GPP SRS Cases OCUDU Cannot Run ({len(OCUDU_UNSUPPORTED)})",
        "",
        "| case | dimension | 3GPP reference | OCUDU constraint | reason |",
        "|---|---|---|---|---|",
    ]
    for u in OCUDU_UNSUPPORTED:
        lines.append(
            f"| `{u['name']}` | `{u['dimension']}` | {u['spec_ref']} | "
            f"`{u['ocudu_ref']}` | {u['reason']} |"
        )

    (out_dir / "srs_report.md").write_text("\n".join(lines) + "\n")
    summary_lines = [f"{item['state']:10s} {item['case']:32s} {_detail_with_srs(item)}" for item in verdicts]
    return summary_lines + ["", totals, f"OCUDU-unsupported SRS cases recorded: {len(OCUDU_UNSUPPORTED)}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated SRS case names")
    parser.add_argument("--dimension", default="", help="filter by SRS dimension")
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
                        help="list all runnable and OCUDU-unsupported SRS cases and exit")
    opts = parser.parse_args()

    if opts.list:
        print(f"=== Runnable SRS Cases ({len(RUNNABLE_CASES)}) ===")
        for idx, case in enumerate(RUNNABLE_CASES, 1):
            print(f"{idx:2d}. {case['name']:32s} [{case['dimension']:15s}] {case['description']}")
        print(f"\n=== OCUDU-Unsupported 3GPP SRS Cases ({len(OCUDU_UNSUPPORTED)}) ===")
        for idx, u in enumerate(OCUDU_UNSUPPORTED, 1):
            print(f"{idx:2d}. {u['name']:44s} [{u['dimension']:16s}] {u['reason']}")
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
        print("no SRS case selected", file=sys.stderr)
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
            item = run_srs_case(case, out_dir, opts.duration, core=opts.core,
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
