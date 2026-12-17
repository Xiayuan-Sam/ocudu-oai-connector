#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Turn an OCUDU configuration file into a runnable ZeroMQ case.

The upstream files are read-only inputs: they are loaded, the radio sections that
need real hardware are dropped and the ZMQ radio is injected. Nothing here writes
into the snapshots, so `make check` keeps passing.
"""

import copy
import re

import yaml

# PRB counts per (common SCS in kHz, channel bandwidth in MHz), 3GPP TS 38.101-1/2.
PRB_TABLE = {
    (15, 5): 25, (15, 10): 52, (15, 15): 79, (15, 20): 106, (15, 25): 133,
    (15, 30): 160, (15, 35): 188, (15, 40): 216, (15, 45): 242, (15, 50): 270,
    (30, 10): 24, (30, 15): 38, (30, 20): 51, (30, 25): 65, (30, 30): 78,
    (30, 40): 106, (30, 45): 119, (30, 50): 133, (30, 60): 162, (30, 70): 189,
    (30, 80): 217, (30, 90): 245, (30, 100): 273,
    (120, 50): 32, (120, 100): 66, (120, 200): 132, (120, 400): 264,
}

# OAI nrUE sample rates in Msps, from get_samplerate_and_bw() in
# repo_oai/openairinterface5g-develop/common/utils/nr/nr_common.c:
# (numerology, PRB) -> (three-quarter rate, six-quarter rate). None = not possible.
RATES = {
    (0, 270): (92.16, 61.44), (0, 242): (46.08, 61.44), (0, 216): (46.08, 61.44),
    (0, 188): (46.08, 61.44), (0, 160): (None, 30.72), (0, 133): (None, 30.72),
    (0, 106): (23.04, 30.72), (0, 52): (11.52, 15.36), (0, 25): (5.76, 7.68),
    (1, 273): (184.32, 122.88), (1, 217): (92.16, 122.88), (1, 189): (92.16, 122.88),
    (1, 162): (None, 61.44), (1, 133): (None, 61.44), (1, 119): (46.08, 61.44),
    (1, 106): (46.08, 61.44), (1, 92): (46.08, 61.44), (1, 51): (23.04, 30.72),
    (1, 24): (11.52, 15.36),
    (3, 32): (92.16, 61.44), (3, 66): (92.16, 122.88), (3, 132): (184.32, 245.76),
}

# Above this rate the host spends its time on the sample plumbing instead of the stack.
MAX_RATE = 122.88


def merge(*configs):
    """Deep-merge configuration files; later files win, as the gNB does."""
    out = {}
    for config in configs:
        _merge_into(out, config)
    return out


def _merge_into(target, source):
    for key, value in source.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _merge_into(target[key], value)
        else:
            target[key] = copy.deepcopy(value)


def prb_count(scs_khz, bandwidth_mhz):
    return PRB_TABLE.get((scs_khz, bandwidth_mhz))


def numerology(scs_khz):
    """Return 3GPP numerology mu for a subcarrier spacing in kHz, or None."""
    return {15: 0, 30: 1, 60: 2, 120: 3, 240: 4}.get(scs_khz)


def choose_rate(numerology, prb, prefer_three_quarter=False, max_rate=MAX_RATE):
    """Return (srate in MHz, three_quarter flag) or None when OAI cannot run the PRB."""
    entry = RATES.get((numerology, prb))
    if entry is None:
        return None
    three_quarter, six_quarter = entry
    if prefer_three_quarter and three_quarter is not None and three_quarter <= max_rate:
        return three_quarter, True
    if six_quarter is None or six_quarter > max_rate:
        return None
    return six_quarter, False


def cells_of(config):
    """Return the cell descriptions in the order the gNB creates them.

    A configuration uses either the inherited `cell_cfg` section or the `cells`
    list, which overrides single properties of the inherited cell.
    """
    base = config.get("cell_cfg") or {}
    overrides = config.get("cells") or []
    if not overrides:
        return [dict(base)]
    return [merge(base, item) for item in overrides]


def zmq_radio(srate, tx_ports, rx_ports, throttling=0.0, tx_gain_backoff=None):
    """Build the `ru_sdr` section that replaces the hardware radio."""
    args = [f"tx_port{i}=tcp://127.0.0.1:{port}" for i, port in enumerate(tx_ports)]
    args += [f"rx_port{i}=tcp://127.0.0.1:{port}" for i, port in enumerate(rx_ports)]
    radio = {
        "device_driver": "zmq",
        "device_args": ",".join(args),
        "srate": srate,
        # The ZMQ radio only accepts gains up to 0 dB.
        "tx_gain": 0,
        "rx_gain": 0,
        "expert_cfg": {"low_phy_dl_throttling": throttling},
    }
    if tx_gain_backoff is not None:
        radio["amplitude_control"] = {"tx_gain_backoff": float(tx_gain_backoff)}
    return radio


def _zmq_tx_gain_backoff(config):
    """Return increased baseband backoff when CSI-RS/PDSCH EPRE boost > 0 dB.

    OCUDU's default 12 dB PAPR backoff assumes 0 dB PDSCH relative to SSS.
    When `pwr_ctrl_offset + pwr_ctrl_offset_ss > 0`, PDSCH amplitude exceeds
    0 dB and clips in OAI's 16-bit ZMQ receiver unless baseband backoff is
    increased by the same dB margin.
    """
    max_boost = 0.0
    for cell in cells_of(config):
        csi = cell.get("csi") or {}
        offset = float(csi.get("pwr_ctrl_offset", 0))
        offset_ss = float(csi.get("pwr_ctrl_offset_ss", 0))
        max_boost = max(max_boost, offset + offset_ss, offset_ss)
    return 12.0 + max_boost if max_boost > 0.0 else None


def apply_core_overlay(config, overlay):
    """Merge the 5GC CU-CP and CU-UP sections of `overlay` onto `config`."""
    core_sections = {key: overlay[key] for key in ("cu_cp", "cu_up") if key in overlay}
    return merge(config, core_sections)


def runnable_config(config, srate, tx_ports, rx_ports, log_dir, log_name="gnb.log",
                    no_core=True, core_overlay=None):
    """Drop the hardware radio and the front-haul section, then inject ZMQ."""
    out = copy.deepcopy(config)
    for section in ("ru_sdr", "ru_ofh"):
        out.pop(section, None)
    if core_overlay is not None:
        out = apply_core_overlay(out, core_overlay)
    elif no_core:
        cu_cp = out.setdefault("cu_cp", {})
        cu_cp.setdefault("amf", {})["no_core"] = True
        # Cycle RRC quickly: one run then exercises many PRACH/RRC rounds.
        cu_cp["request_pdu_session_timeout"] = 1
        cu_cp["inactivity_timer"] = 1
    out["ru_sdr"] = zmq_radio(srate, tx_ports, rx_ports, tx_gain_backoff=_zmq_tx_gain_backoff(out))
    out["log"] = {"filename": f"{log_dir}/{log_name}", "all_level": "info"}
    if "fixed_sib1_mcs" in out.get("cell_cfg", {}).get("pdsch", {}):
        out["log"]["broadcast_enabled"] = True
    out["pcap"] = {
        "mac_enable": False, "mac_filename": f"{log_dir}/mac.pcap",
        "ngap_enable": False, "ngap_filename": f"{log_dir}/ngap.pcap",
        "xnap_enable": False, "xnap_filename": f"{log_dir}/xnap.pcap",
    }
    return out


def dump(config, path):
    path.write_text(yaml.safe_dump(config, sort_keys=False))


# --- gNB startup output ------------------------------------------------------

_SUMMARY = re.compile(
    r"Cell pci=(?P<pci>\d+), bw=(?P<bandwidth_mhz>\d+) MHz, (?P<tx_antennas>\d+)T(?P<rx_antennas>\d+)R, "
    r"dl_arfcn=(?P<arfcn>\d+) \(n(?P<band>\d+)\), dl_freq=(?P<dl_freq_mhz>[\d.]+) MHz"
    r"(?:,\s*dl_ssb_arfcn=\d+,\s*ul_freq=(?P<ul_freq_mhz>[\d.]+) MHz)?")
_DERIVED = re.compile(
    r"SSB derived parameters for cell: \d+, band: (?P<band>\d+), dl_arfcn:(?P<arfcn>\d+), "
    r"nof_crbs: (?P<prb>\d+) scs:(?P<scs_khz>\d+)kHz")
_OFFSET = re.compile(r"SSB offset pointA:\s*(\d+)")
_K_SSB = re.compile(r"k_SSB:\s*(\d+)")
_INT_KEYS = ("pci", "band", "arfcn", "bandwidth_mhz", "tx_antennas", "rx_antennas",
             "prb", "scs_khz", "offset_to_point_a", "k_ssb")


def arfcn_to_hz(arfcn):
    """NR-ARFCN to centre frequency, TS 38.104 Table 5.4.2.1-1."""
    if arfcn < 600000:
        return int(round(arfcn * 5e3))
    if arfcn < 2016667:
        return int(round(3e9 + (arfcn - 600000) * 15e3))
    return int(round(24.25008e9 + (arfcn - 2016667) * 60e3))


def _collect(text, pattern):
    return [match.groupdict() for match in (pattern.search(line) for line in text.splitlines()) if match]


def parse_cells(summary_text, derived_text=""):
    """Merge the two blocks the gNB prints per activated cell.

    `summary_text` carries the one-line cell summary (bandwidth, antenna count,
    centre frequency), `derived_text` the SSB derivation (PRB count, SCS, offsets).
    They are matched by the order the cells are announced in, which both keep.
    """
    summaries = _collect(summary_text, _SUMMARY)
    derived = _collect(derived_text, _DERIVED)
    offsets = [int(value) for value in re.findall(_OFFSET, derived_text)]
    k_ssb = [int(value) for value in re.findall(_K_SSB, derived_text)]
    cells = []
    for index, cell in enumerate(summaries):
        if index < len(derived):
            cell.update(derived[index])
        if index < len(offsets):
            cell["offset_to_point_a"] = offsets[index]
        if index < len(k_ssb):
            cell["k_ssb"] = k_ssb[index]
        for key in _INT_KEYS:
            if key in cell:
                cell[key] = int(cell[key])
        cell["dl_freq_hz"] = (int(round(float(cell["dl_freq_mhz"]) * 1e6))
                              if "dl_freq_mhz" in cell else arfcn_to_hz(cell["arfcn"]))
        if cell.get("ul_freq_mhz") is not None:
            cell["ul_freq_hz"] = int(round(float(cell["ul_freq_mhz"]) * 1e6))
        else:
            cell.pop("ul_freq_mhz", None)
            cell["ul_freq_hz"] = cell["dl_freq_hz"]
        cells.append(cell)
    return cells


def complete(cell, target):
    """Fill what the startup line may omit from the configuration we already resolved.

    The standalone gNB prints the PRB count and SCS of every cell; the DU of a split
    deployment does not, so the values taken from the configuration are used instead.
    """
    cell.setdefault("scs_khz", int(target["common_scs"]))
    cell.setdefault("prb", int(target["prb"]))
    cell.setdefault("offset_to_point_a", 0)
    cell.setdefault("k_ssb", 0)
    min_k1 = (target.get("pucch") or {}).get("min_k1")
    min_k2 = (target.get("pusch") or {}).get("min_k2")
    min_k = [int(v) for v in (min_k1, min_k2) if v is not None]
    if min_k and min(min_k) < 3:
        cell["rx2tx"] = max(1, min(min_k))
    return cell


def ue_args(cell):
    """Map the gNB cell parameters onto the nrUE command line."""
    scs = cell["scs_khz"]
    band = cell["band"]
    offset = cell.get("offset_to_point_a", 0)
    k_ssb = cell.get("k_ssb", 0)
    # TS 38.211 Section 7.4.3.1:
    # - FR1: offsetToPointA counts 15 kHz RBs, k_SSB counts 15 kHz subcarriers.
    # - FR2: offsetToPointA counts 60 kHz RBs, k_SSB counts common_scs subcarriers.
    if band >= 257 or scs >= 120:
        step = max(1, scs // 60)
        ssb = (12 * offset) // step + k_ssb
    else:
        step = max(1, scs // 15)
        ssb = (12 * offset + k_ssb) // step
    ul_freq_hz = cell.get("ul_freq_hz", cell["dl_freq_hz"])
    out = {
        "numerology": numerology(scs),
        "prb": cell["prb"],
        "band": band,
        "dl_freq_hz": cell["dl_freq_hz"],
        "ul_offset_hz": ul_freq_hz - cell["dl_freq_hz"],
        "ssb": ssb,
        "ue_tx": cell["rx_antennas"],
        "ue_rx": cell["tx_antennas"],
    }
    if "rx2tx" in cell:
        out["rx2tx"] = cell["rx2tx"]
    return out
