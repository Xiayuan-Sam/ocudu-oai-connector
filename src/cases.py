#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Case inventory: the gNB configurations shipped by the OCUDU snapshot.

Only the configurations that describe a whole cell are run, plus the CU/DU
split example. Every other file in the upstream `configs/` directory is listed
as skipped together with the reason, so the report always accounts for the
complete library.
"""

from pathlib import Path

import yaml

import derive

ROOT = Path(__file__).resolve().parent.parent
CONFIGS = ROOT / "repo_ocudu/ocudu-main/configs"

# Cell configurations: one gNB process, one or more cells, one nrUE.
CELL_CASES = [
    # name, upstream configuration, note
    ("n78_20mhz_b200", "gnb_rf_b200_tdd_n78_20mhz.yml", "n78, 20 MHz, 30 kHz, 1T1R"),
    ("n78_custom_cell_properties", "gnb_custom_cell_properties.yml",
     "cells: overrides the inherited cell: PCI 10 at 10 MHz"),
    ("n78_20mhz_2x2_ofh", "gnb_ru_rpqn4800e_tdd_n78_20mhz_2x2.yml", "2T2R, 20 MHz, qam256"),
    ("n78_100mhz_4x2_ofh", "gnb_ru_ran550_tdd_n78_100mhz_4x2.yml", "4T2R, 100 MHz"),
    ("n78_100mhz_4x4_capacity", "cell_cfg_mid_band_capacity_layer.yml", "4T4R, 100 MHz, capacity layer"),
    ("n28_10mhz_2x2_coverage", "cell_cfg_low_band_coverage_layer.yml", "n28 FDD, 10 MHz, 15 kHz, 2T2R"),
    ("n3_20mhz_fdd_n310", "gnb_rf_n310_fdd_n3_20mhz.yml", "n3 FDD, 20 MHz, 15 kHz"),
    ("n3_20mhz_fdd_b210", "gnb_rf_b210_fdd_srsUE.yml", "n3 FDD with dedicated PDCCH/PRACH/qam64"),
]

# One configuration per cell that needs a peer gNB or a split fronthaul.
MULTI_CASES = [
    ("cu_du_split", ("cu.yml", "du_rf_b200_tdd_n78_20mhz.yml"),
     "CU and DU as two processes, F1 over loopback, n78 20 MHz"),
]

SKIP_REASONS = {
    # Both are known not to run in this harness.
    "gnb_ru_picocom": "the example does not pass the OCUDU cell validator (PRACH start overlaps PUCCH)",
    "xnap": "binds 10.10.1.0/24 and 10.10.2.0/24, absent on this host, and needs a peer gNB",
    "testmode": "PHY self-test overlay, no air interface for the nrUE",
    "amf": "needs an AMF pool / SCTP multi-homing setup",
    "cu_cp": "CU-CP example, cu.yml covers the split case",
    "cu_up": "CU-UP example, cu.yml covers the split case",
    "cu_up_f1u": "CU-UP F1-U socket example, needs a separate CU-CP process",
    "cu_up_multiple": "CU-UP placement example, needs separate CU-CP and CU-UP processes",
    "du_f1u": "DU F1-U socket example, needs a CU to connect to",
    "cu": "CU example, cu.yml covers the split case",
    "ngu_multiple_sockets": "NG-U socket overlay, needs a core network",
    "eps_fallback": "NAS signalling overlay, needs a core network",
    "mobility": "multi-cell mobility overlay, one cell in this harness",
    "geo_ntn": "non-terrestrial network, needs an LMF and satellite ephemeris",
    "geo_coordinates": "location reporting overlay, needs an LMF",
    "slicing": "slicing overlay, needs a core network to be observable",
    "qos": "QoS flow overlay, needs a core network to be observable",
    "sibs": "SIB scheduling overlay, needs neighbour cells to be observable",
    "srb": "SRB overlay, needs a core network to be observable",
    "low_latency": "TDD timing overlay for a 20 MHz cell",
    "mimo_usrp": "antenna overlay, needs a 2T2R cell",
    "cell_cfg_max": "capacity overlay for a specific UE count",
    "cell_cfg_pucch": "PUCCH overlay for a specific resource set",
    "debug": "logging and capture overlay",
}


def skip_reason(name):
    """Match the most specific prefix, e.g. cu_up_multiple* before cu_up*."""
    for prefix in sorted(SKIP_REASONS, key=len, reverse=True):
        if name.startswith(prefix):
            return SKIP_REASONS[prefix]
    return "not a complete cell configuration"


def inventory():
    """Classify every configuration file of the snapshot, one row per runnable case."""
    rows, covered = [], set()
    for name, config, note in CELL_CASES:
        rows.append({"name": name, "kind": "cell", "files": [config], "note": note})
        covered.add(config)
    for name, configs, note in MULTI_CASES:
        rows.append({"name": name, "kind": "split",
                     "files": list(configs), "note": note})
        covered.update(configs)
    for path in sorted(CONFIGS.glob("*.yml")):
        if path.name not in covered:
            rows.append({"name": path.stem, "kind": "skip", "files": [path.name],
                         "note": skip_reason(path.stem)})
    return rows


def load(name):
    """Read one upstream configuration file."""
    return yaml.safe_load((CONFIGS / name).read_text()) or {}


def plan(case):
    """Return the derived runnable description of a case, or the reason it cannot run.

    The result carries the cell that the UE should attach to plus the sample rate
    the ZMQ radio has to use. Both sides have to agree on it, and OAI only supports
    a fixed set of PRB/rate pairs, so an unsupported cell is a declared skip.
    """
    try:
        configs = {name: load(name) for name in case["files"]}
    except FileNotFoundError as exc:
        return {"error": f"missing configuration: {exc.filename}"}
    merged = derive.merge(*configs.values())
    # A split case keeps the CU and the DU apart: only the DU describes the cell.
    source = merged
    if case["kind"] == "split":
        source = next((config for config in configs.values() if "cell_cfg" in config), merged)

    cells = derive.cells_of(source)
    if not cells or "band" not in cells[0]:
        return {"error": "no cell configuration in the merged files"}

    supported = []
    for cell in cells:
        scs = cell.get("common_scs")
        bandwidth = cell.get("channel_bandwidth_MHz")
        if scs is None or bandwidth is None:
            continue
        prb = derive.prb_count(scs, bandwidth)
        if prb is None:
            continue
        mu = derive.numerology(scs)
        if mu is None:
            continue
        rate = derive.choose_rate(mu, prb)
        if rate is None:
            continue
        supported.append({**cell, "prb": prb, "srate": rate[0], "three_quarter": rate[1]})
    if not supported:
        cell = cells[0]
        return {"error": (f"no cell the nrUE can run: {len(cells)} cell(s), first is "
                          f"n{cell.get('band')} / {cell.get('channel_bandwidth_MHz')} MHz / "
                          f"{cell.get('common_scs')} kHz")}

    # The radio covers every cell at once, so the sample rate is the highest one.
    srate = max(cell["srate"] for cell in supported)
    return {"config": merged, "configs": configs, "cells": cells, "supported": supported,
            "target": supported[0], "srate": srate,
            "tx_antennas": sum(cell.get("nof_antennas_dl", 1) for cell in supported),
            "rx_antennas": sum(cell.get("nof_antennas_ul", 1) for cell in supported),
            "three_quarter": supported[0]["three_quarter"] and supported[0]["srate"] == srate}
