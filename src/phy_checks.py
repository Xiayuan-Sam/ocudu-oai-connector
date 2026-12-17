# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Check broadcast, scheduling and decoding evidence from the actual radio run."""

import re

import matrix


def _fields(record):
    return dict(re.findall(r"\b([\w-]+)=([^,\s]+)", record))


def _grants(log, direction):
    """Separate co-scheduled UL and DL grants. Keep the radio slot for CRC matching."""
    for line in log.splitlines():
        if "[SCHED" not in line or f"{direction}: ue=" not in line:
            continue
        slot = re.search(r"\[\s*(\d+\.\d+)\]", line)
        for entry in re.split(r", (?=[A-Za-z0-9_-]+: )", line):
            if f"{direction}: ue=" in entry:
                yield (slot[1] if slot else None), _fields(entry)


def _phy(log, channel):
    for line in log.splitlines():
        if "[PHY" in line and f"{channel}:" in line:
            yield line


def _number(record, key):
    value = record.get(key, "")
    return int(value) if value.isdecimal() else -1


def _common(cfg, log):
    common = cfg.get("pdcch", {}).get("common", {})
    checks = {}
    for key, label in (("coreset0_index", "Coreset"), ("ss0_index", "Searchspace")):
        if key in common:
            checks[f"{label} index {common[key]}"] = bool(
                re.search(rf"{label} index:\s*{common[key]}\b", log))
    for key, label in (("nof_ul_slots", "nrofUplinkSlots"), ("nof_dl_slots", "nrofDownlinkSlots"),
                       ("nof_ul_symbols", "nrofUplinkSymbols"), ("nof_dl_symbols", "nrofDownlinkSymbols")):
        if key in cfg.get("tdd_ul_dl_cfg", {}):
            value = cfg["tdd_ul_dl_cfg"][key]
            checks[f"SIB1 {label}={value}"] = bool(re.search(rf'"{label}":\s*{value}\b', log))
    return checks


def _rach_config(cfg, log):
    """Read the ASN.1 SIB1 dump, never the input YAML at the start of gnb.log."""
    prach = cfg.get("prach", {})
    checks = {}
    for key, label, prefix in (
        ("prach_config_index", "prach-ConfigurationIndex", ""),
        ("zero_correlation_zone", "zeroCorrelationZoneConfig", ""),
        ("prach_frequency_start", "msg1-FrequencyStart", ""),
        ("ra_resp_window", "ra-ResponseWindow", "sl"),
        ("power_ramping_step_db", "powerRampingStep", "dB"),
        ("preamble_trans_max", "preambleTransMax", "n"),
        ("preamble_rx_target_pw", "preambleReceivedTargetPower", ""),
    ):
        if key in prach:
            value = f"{prefix}{prach[key]}"
            checks[f"SIB1 {label}={value}"] = bool(re.search(rf'"{label}":\s*"?{value}\b', log))
    if "nof_ssb_per_ro" in prach or "nof_cb_preambles_per_ssb" in prach:
        ratio = {"1/2": "oneHalf", "1/8": "oneEighth", "1": "one"}[str(prach.get("nof_ssb_per_ro", 1))]
        count = prach.get("nof_cb_preambles_per_ssb", r"\d+")
        checks["SIB1 SSBs and contention preambles per RO"] = bool(re.search(
            rf'"ssb-perRACH-OccasionAndCB-PreamblesPerSSB":\s*\{{\s*"{ratio}":\s*"n{count}"', log))
    if "total_nof_ra_preambles" in prach:
        # SIB1 omits the optional field for the default of 64.
        total = re.search(r'"totalNumberOfRA-Preambles":\s*(\d+)', log)
        checks["SIB1 total RA preambles"] = (int(total[1]) if total else 64) == prach["total_nof_ra_preambles"]
    return checks


def _ssb(cfg, log, ue):
    ssb = cfg.get("ssb", {})
    beams = {b["ssb_index"] for b in ssb.get("beams", [{"ssb_index": 0}])}
    decoded = {int(i) for i in re.findall(r"pbch decoded .*?ssb index (\d+)", ue)}
    arfcn = re.search(r"SSB arfcn:\s*(\d+)", log)
    checks = {
        "PBCH decoded on advertised beam": bool(beams & decoded),
        "UE PCI and SSB frequency": bool(arfcn and re.search(
            rf"phyCellID \d+->{cfg['pci']}, arfcn_ssb \d+->{arfcn[1]}\b", ue)),
        "SSB carrier": bool(re.search(rf"dl_arfcn:\s*{cfg['dl_arfcn']}\b", log)),
        **_common(cfg, log), **_rach_config(cfg, log),
    }
    if "beams" in ssb:
        bitmap = sum(128 >> i for i in beams)
        checks["SIB1 beam bitmap"] = f'"inonegroup": "{bitmap:02x}"' in log.lower()
    if "ssb_period" in ssb:
        checks["SIB1 SSB period"] = f'"ssb-PeriodicityServingCell": "ms{ssb["ssb_period"]}"' in log
    if "ssb_block_power_dbm" in ssb:
        checks["SIB1 SSB power"] = f'"ss-PBCH-BlockPower": {ssb["ssb_block_power_dbm"]}' in log
    return checks


def _prach(cfg, log, ue):
    prach = cfg.get("prach", {})
    root = prach.get("prach_root_sequence_index", r"\d+")
    preambles = {idx for line in _phy(log, "PRACH") if re.search(rf"\brsi={root}\b.*detected_preambles=", line)
                 for idx in re.findall(r"\{idx=(\d+)", line)}
    checks = {"PRACH preamble detected": bool(preambles), **_rach_config(cfg, log)}
    if "two_step" in prach:
        msg_a = prach["two_step"]
        start = msg_a["prb_start"]
        allocation = f"prb=[{start}, {start + msg_a['nof_prbs_per_msgA_po']})"
        checks.update({
            "MsgA transmitted": "RA-MsgA-PUSCH transmitted" in ue,
            "MsgA decoded": any(_fields(line).get("n_rapid") in preambles and allocation in line and "crc=OK" in line
                                 for line in _phy(log, "PUSCH") if "n_rapid=" in line),
            "MsgB scheduled": "MsgB: msgb-rnti=" in log,
            "Two-step RA succeeded": "2-Step RA procedure succeeded" in ue,
        })
    else:
        checks["Four-step RA succeeded"] = "RA-Msg3 transmitted" in ue and "4-Step RA procedure succeeded" in ue
        if "fixed_msg3_mcs" in prach:
            checks["Msg3 MCS"] = any("msg3_delay" in g and g.get("mcs") == str(prach["fixed_msg3_mcs"])
                                     for _, g in _grants(log, "UL"))
    return checks


def _transmissions(log, channel):
    """Join each grant to the corresponding PHY result, excluding failed uplink CRCs."""
    uplink = channel == "pusch"
    results = {}
    for line in _phy(log, channel.upper()):
        if uplink and "crc=OK" not in line:
            continue
        match = re.search(r"\[\s*(\d+\.\d+)\] P[UD]SCH: rnti=(\w+) (?:harq_id|h_id)=(\d+)\b", line)
        if match:
            results[match.groups()] = line
    for slot, grant in _grants(log, "UL" if uplink else "DL"):
        key = (slot, grant.get("rnti" if uplink else "c-rnti"), grant.get("h_id"))
        if key in results:
            yield grant, results[key]


def _configured_grant(cg, transmissions, ue):
    kind = 2 if cg["type2"] else 1
    marker = f"Configured Grant Type {kind} " + ("activated" if kind == 2 else "active")
    activated = any(marker in line and f"period={cg['periodicity_slots']} " in line
                    and re.search(rf"\bmcs={cg['mcs']}\b", line) for line in ue.splitlines())
    decoded = any(g.get("ss_id") == "0" and g.get("k2") == "0" and _number(g, "mcs") == cg["mcs"]
                  for g, _ in transmissions)
    checks = {f"Configured Grant Type {kind} activation": activated,
              "Configured grant PUSCH decoded": decoded}
    if kind == 2:
        checks["Configured grant confirmation"] = "Sent Configured Grant Confirmation MAC CE" in ue
    return checks


def _pucch(cfg, log, ue):
    pucch = cfg.get("pucch", {})
    formats = re.findall(r"f(\d)", pucch.get("formats", "f1_and_f2"))
    decoded = {fmt: [] for fmt in formats}
    for line in _phy(log, "PUCCH"):
        fmt = _fields(line).get("format")
        if fmt in decoded and re.search(r"\b(?:(?:ack|csi1)=[01]+|sr=(?:yes|1))\b", line):
            decoded[fmt].append(line)
    checks = {}
    for fmt, lines in decoded.items():
        checks[f"PUCCH format {fmt} decoded"] = bool(lines)
        if pucch.get(f"f{fmt}_intraslot_freq_hop"):
            # Initial common HARQ-ACK resources can hop even with dedicated hopping disabled.
            checks[f"Format {fmt} dedicated hopping"] = any(
                re.search(r"\bprb2=\d+\b", line) and
                (fmt not in ("0", "1") or re.search(r"\bsr=(?:1|yes)\b", line)) for line in lines)
    if "pucch_resource_common" in pucch:
        index = pucch["pucch_resource_common"]
        checks[f"SIB1 PUCCH common index {index}"] = bool(re.search(rf'"pucch-ResourceCommon":\s*{index}\b', log))
    if "p0_nominal" in pucch:
        checks["SIB1 PUCCH nominal power"] = bool(re.search(rf'"p0-nominal":\s*{pucch["p0_nominal"]}\b', log))
    if "sr_period_ms" in pucch:
        slots_per_ms = cfg["common_scs"] // 15
        period = int(pucch["sr_period_ms"] * slots_per_ms)
        slots = [int(frame) * 10 * slots_per_ms + int(slot) for frame, slot in re.findall(
            r"\[\s*(\d+)\.(\d+)\] PUCCH: .*?\bsr=(?:yes|no)\b", log)]
        checks["SR periodicity"] = any(b - a == period for a, b in zip(slots, slots[1:]))
    if "repetition_factors" in pucch:
        factor = max(pucch["repetition_factors"])
        checks[f"PUCCH repetition x{factor}"] = bool(re.search(
            rf"\[SCHED\s*\].*PUCCH burst: rnti=\w+ format=[{''.join(formats)}] reps={factor}\b", log))
    if "min_k1" in pucch:
        checks["Requested K1 scheduled"] = any(g.get("k1") == str(pucch["min_k1"])
                                              for _, g in _grants(log, "DL") if g.get("ss_id") == "2")
    if "srs" in cfg:
        checks["SRS alongside PUCCH"] = any(_phy(log, "SRS"))
        end = 14 - cfg["srs"]["max_nof_sym_per_slot"]
        checks["SRS-shortened PUCCH"] = any(f"symb=[0, {end})" in line for line in decoded["1"])
    return checks


def _pdcch(cfg, log, ue):
    pdcch = cfg.get("pdcch", {})
    common = pdcch.get("common", {})
    dedicated = pdcch.get("dedicated", {})
    records = [_fields(line) for line in _phy(log, "PDCCH")]
    checks = _common(cfg, log)
    for ss_id, candidates in (("1", common.get("ss1_n_candidates")),
                              ("2", dedicated.get("ss2_n_candidates"))):
        if not candidates:
            continue
        allowed = {str(2 ** n) for n, count in enumerate(candidates) if count}
        observed = {r.get("al") for r in records if r.get("ss_id") == ss_id}
        checks[f"SS{ss_id} aggregation levels"] = bool(observed) and observed <= allowed
    expected = {"0_1", "1_1"} if dedicated.get("dci_format_0_1_and_1_1", True) else {"0_0", "1_0"}
    formats = {r.get("format") for r in records if r.get("ss_id") == "2"}
    checks[f"SS2 DCI {' and '.join(sorted(expected))}"] = expected <= formats
    dl = [g for _, g in _grants(log, "DL")]
    if "max_coreset0_duration" in common:
        checks["CORESET0 duration"] = any(g.get("ss_id") == "1" and
            0 < _number(g, "cs_dur") <= common["max_coreset0_duration"] for g in dl)
    for key, field in (("coreset1_duration", "cs_dur"), ("coreset1_l_crb", "cs_len"),
                       ("coreset1_rb_start", "cs_start"), ("ss2_type", "css")):
        if key in dedicated:
            value = str(dedicated[key]) if field != "css" else str(dedicated[key] == "common").lower()
            checks[key] = any(g.get("ss_id") == "2" and g.get(field) == value for g in dl)
    return checks


def _rb_in_range(grant, cfg):
    rb = re.fullmatch(r"\[(\d+)\.\.(\d+)\)", grant.get("rb", ""))
    if not rb:
        return False
    start, end = map(int, rb.groups())
    return (cfg.get("start_rb", 0) <= start < end <= cfg.get("end_rb", 275)
            and cfg.get("min_rb_size", 1) <= end - start <= cfg.get("max_rb_size", 275))


def _shared_channel(channel, cfg, log, ue):
    params = cfg.get(channel, {})
    uplink = channel == "pusch"
    transmissions = list(_transmissions(log, channel))
    dedicated = [(g, line) for g, line in transmissions if g.get("ss_id") == "2"]
    grants = [g for g, _ in dedicated]
    phy = [line for _, line in dedicated]
    checks = _common(cfg, log)
    checks["Dedicated PUSCH CRC OK" if uplink else "Dedicated PDSCH transmitted"] = bool(grants)
    if uplink:
        if "cg" in cfg:
            checks.update(_configured_grant(cfg["cg"], transmissions, ue))
        if "min_k2" in params:
            checks["Requested K2 scheduled"] = any(g.get("k2") == str(params["min_k2"]) for g in grants)
        if "srs" in cfg:
            checks["SRS alongside PUSCH"] = any(_phy(log, "SRS"))
            checks["SRS-shortened PUSCH"] = any(re.search(r"symb=\[0, (?:[1-9]|1[0-3])\)", line) for line in phy)
        if cfg.get("ul_common", {}).get("freq_shift_7p5khz"):
            checks["SIB1 7.5 kHz frequency shift"] = '"frequencyShift7p5khz": "true"' in log
        if "p0_nominal_with_grant" in params:
            p0 = params["p0_nominal_with_grant"]
            checks["SIB1 PUSCH nominal power"] = bool(re.search(rf'"p0-NominalWithGrant":\s*{p0}\b', log))
        if "beta_offset_ack_idx_1" in params:
            checks["UCI on PUSCH"] = any(re.search(r"\back=[01]+\b", line) for line in phy)
    else:
        if "dc_offset" in params:
            bandwidth = re.search(r'"carrierBandwidth":\s*(\d+)', log)
            if params["dc_offset"] == "outside":
                location = 3300
            elif bandwidth:
                location = 6 * int(bandwidth[1]) + int(params["dc_offset"])
            else:
                location = None
            checks["SIB1 downlink DC location"] = bool(re.search(rf'"txDirectCurrentLocation":\s*{location}\b', log))
        if "fixed_sib1_mcs" in params:
            for name in ("SIB1", "RAR"):
                mcs = params[f"fixed_{name.lower()}_mcs"]
                checks[f"{name} MCS {mcs}"] = bool(re.search(rf"\[SCHED\s*\].*\b{name}: [^,\n]*\bmcs={mcs}\b", log))
        if "nof_harqs" in params:
            checks["PDSCH HARQ process limit"] = bool(grants) and all(
                0 <= _number(g, "h_id") < params["nof_harqs"] for g in grants)
        if "pdcch" in cfg and "dmrs_additional_position" not in params:
            start = cfg["pdcch"].get("dedicated", {}).get("coreset1_duration", 3)
            checks["PDSCH start symbol"] = any(f"symb=[{start}, 14)" in line for line in phy)
        if "tdd_ul_dl_cfg" in cfg:
            end = cfg["tdd_ul_dl_cfg"]["nof_dl_symbols"]
            checks["Special-slot PDSCH"] = any(f", {end}) mod=" in line for line in phy)

    # Require the combination of requested settings on the same transmission.
    matching = grants
    for key, field in (("enable_transform_precoding", "tp"), ("mcs_table", "table"),
                       ("interleaving_bundle_size", "bundle"), ("max_nof_rep", "reps")):
        if key in params:
            value = str(params[key]).lower()
            matching = [g for g in matching if g.get(field, "").lower() == value]
            checks[f"{channel.upper()} {key}={value}"] = bool(matching)
    if "dmrs_additional_position" in params:
        count = 1 + params["dmrs_additional_position"]
        checks[f"{count} DMRS symbols"] = any(g.get("dmrs") == str(count) for g in matching)
    if "resource_allocation" in params:
        expected = {"0"} if params["resource_allocation"] == "type0" else {"0", "1"}
        checks["PDSCH frequency allocation"] = expected <= {g.get("fdra") for g in grants}
    if "min_ue_mcs" in params:
        checks["Scheduled MCS range"] = any(
            params["min_ue_mcs"] <= _number(g, "mcs") <= params["max_ue_mcs"] for g in matching)
    if "max_rank" in params:
        ranks = [_number(g, "ri") for g in grants if g.get("newtx") == "true"]
        checks["Scheduled rank"] = bool(ranks) and min(ranks) >= 1 and max(ranks) == params["max_rank"]
    if any(k in params for k in ("min_rb_size", "max_rb_size", "start_rb", "end_rb")):
        checks["Dedicated RB limits"] = bool(grants) and all(_rb_in_range(g, params) for g in grants)
    return checks


def apply(res, case, out_dir, channel):
    """Attach the observed feature checks without overwriting a startup or link failure."""
    cfg = case["cell_cfg"]
    log = matrix.read(out_dir / "gnb.log")
    ue = matrix.read(out_dir / "ue.log")
    if channel in ("pdsch", "pusch"):
        checks = _shared_channel(channel, cfg, log, ue)
    else:
        checker = {"ssb": _ssb, "pdcch": _pdcch, "pucch": _pucch, "prach": _prach}[channel]
        checks = checker(cfg, log, ue)
    res.setdefault("checks", {}).update(checks)
    missing = [key for key, passed in checks.items() if not passed]
    if missing and res["state"] == "PASS":
        res["state"] = "INCOMPLETE"
        res["reason"] = "Missing or inconsistent PHY evidence for " + ", ".join(missing)
    return res
