#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Run the configuration matrix: every whole-cell configuration of the OCUDU snapshot.

A case is derived from the upstream configuration files (never modified), started
with the ZMQ radio, and judged by what the two stacks report. Configurations that
cannot run in this harness, and cases that fail, are recorded with the reason
instead of being tuned into passing.
"""

import argparse
import copy
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time

import yaml

import cases
import derive
import link
import payload

ROOT = Path(__file__).resolve().parent
BUILD = ROOT.parent / "build/ocudu"
UE_BIN = ROOT.parent / "build/oai/nr-uesoftmodem"
UE_CONF = ROOT / "configs/ue_zmq.conf"
CORE_CONFIG = ROOT / "configs/gnb_zmq_with_core.yml"
UECAP = ROOT.parent / "repo_oai/openairinterface5g-develop/targets/PROJECTS/GENERIC-NR-5GC/CONF"
OUT = ROOT.parent / "results/matrix"

STARTUP_TIMEOUT = 25.0
STOP_TIMEOUT = 8.0


def free_ports(count):
    """Reserve `count` distinct loopback ports by binding them once."""
    socks, ports = [], []
    for _ in range(count):
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        socks.append(sock)
        ports.append(sock.getsockname()[1])
    for sock in socks:
        sock.close()
    return ports


def _line_buffered(cmd):
    """A redirected pipe is block buffered; the summary lines must show up early."""
    return ["stdbuf", "-oL", *[str(part) for part in cmd]]


def read(path):
    path = Path(path)
    return path.read_text(errors="replace") if path.exists() else ""


class Proc:
    """One process of a case, in its own session so it can be stopped completely."""

    def __init__(self, cmd, cwd, log, env=None):
        self.log = Path(log)
        with self.log.open("w") as out:
            self.handle = subprocess.Popen(_line_buffered(cmd), cwd=cwd, stdout=out,
                                           stderr=subprocess.STDOUT, start_new_session=True,
                                           env=dict(os.environ, **(env or {})))

    def alive(self):
        return self.handle.poll() is None

    def stop(self):
        if not self.alive():
            return self.handle.poll()
        for sig, timeout in ((signal.SIGTERM, STOP_TIMEOUT), (signal.SIGKILL, 2.0)):
            try:
                os.killpg(self.handle.pid, sig)
            except ProcessLookupError:
                break
            try:
                self.handle.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                continue
            break
        return self.handle.poll()


def wait_for(procs, pattern, timeout=STARTUP_TIMEOUT, files=()):
    """Wait until `pattern` shows up in any tracked log, or a process dies, or timeout."""
    paths = [proc.log for proc in procs] + [Path(path) for path in files]
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if any(pattern in read(path) for path in paths):
            return True
        if not all(proc.alive() for proc in procs):
            # One last read: the process may have logged its verdict before exiting.
            return any(pattern in read(path) for path in paths)
        time.sleep(0.2)
    return any(pattern in read(path) for path in paths)


def ue_command(args, three_quarter, ports):
    """Build the nrUE command line for the derived cell and the allocated ports."""
    ue_tx, ue_rx = args["ue_tx"], args["ue_rx"]
    cmd = [str(UE_BIN),
           "-r", str(args["prb"]), "--numerology", str(args["numerology"]),
           "--band", str(args["band"]), "-C", str(args["dl_freq_hz"]),
           "--ssb", str(args["ssb"]),
           "--ue-fo-compensation", "--ue-capability-rx2tx", str(args.get("rx2tx", 3)),
           "--device.name", "oai_zmqdevif",
           "--zmq.[0].tx_channels", ",".join(f"tcp://127.0.0.1:{port}" for port in ports["ue_tx"]),
           "--zmq.[0].rx_channels", ",".join(f"tcp://127.0.0.1:{port}" for port in ports["gnb_tx"]),
           "--RUs.[0].nb_tx", str(ue_tx), "--RUs.[0].nb_rx", str(ue_rx)]
    if args.get("ul_offset_hz"):
        cmd += ["--CO", str(args["ul_offset_hz"])]
    if three_quarter:
        cmd.append("-E")
    if max(ue_tx, ue_rx) > 1:
        cmd += ["--ue-nb-ant-tx", str(ue_tx), "--ue-nb-ant-rx", str(ue_rx),
                "--uecap_file", str(UECAP / f"uecap_ports{max(ue_tx, ue_rx)}.xml")]
    if UE_CONF.exists():
        cmd += ["-O", str(UE_CONF)]
    return cmd


def milestones(gnb_text, cu_text, ue_text, core=False, payload_res=None, harq=None):
    """The connection milestones that both sides report, in protocol order."""
    cp_text = cu_text or gnb_text
    if harq is None:
        harq = payload.harq_stats(gnb_text, ue_text)
    reached = {
        "cell up": "Cell pci=" in gnb_text,
        "SSB derived": "SSB derived parameters" in gnb_text,
        "UE synced": "UE synchronized" in ue_text,
        "PRACH": "PRACH" in gnb_text,
        "RAR": "RAR-Msg2 decoded" in ue_text,
        "Msg3": "crc=OK" in gnb_text,
        "RRC setup": '"RRC Setup Procedure" finished successfully' in cp_text,
        "RRC connected": "NR_RRC_CONNECTED" in ue_text,
        "0 HARQ failures": bool(harq["ok"]),
    }
    if core:
        ping = (payload_res or {}).get("ping") or {}
        tp = (payload_res or {}).get("throughput") or {}
        reached.update({
            "NG setup": '"NG Setup Procedure" finished successfully' in cp_text,
            "registration": "Received Registration Accept" in ue_text,
            "PDU session (UE)": "PDU Session Establishment Accept" in ue_text,
            "PDU session (gNB)": '"PDU Session Resource Setup Procedure" finished successfully' in cp_text,
            "UE tunnel": payload.parse_ue_tun(ue_text) is not None,
            "ping": bool(ping.get("ok")),
            "UL payload": int(tp.get("ul_bytes", 0)) > 0,
            "DL payload": int(tp.get("dl_bytes", 0)) > 0,
        })
    return reached


def spec(plan):
    """The cell parameters the case runs with, as they end up in the report."""
    target = plan["target"]
    return {"band": int(target["band"]), "bandwidth_mhz": target["channel_bandwidth_MHz"],
            "scs_khz": target["common_scs"], "prb": target["prb"], "srate": plan["srate"],
            "antennas": f"{plan['tx_antennas']}T{plan['rx_antennas']}R"}


def _incomplete(reached, core=False, payload_res=None, harq=None):
    """Name the first step of the connection that both sides did not agree on."""
    harq_detail = payload.format_harq_failures(harq or {})
    harq_reason = f"HARQ failures detected ({harq_detail})" if harq_detail else "HARQ failures detected"
    order = [("UE synced", "the UE did not synchronise with the cell"),
             ("PRACH", "the gNB did not detect a PRACH"),
             ("RAR", "the UE did not decode the RAR"),
             ("Msg3", "Msg3 PUSCH was not decoded (crc=KO)"),
             ("RRC setup", "the gNB did not complete the RRC setup"),
             ("RRC connected", "the UE never reached RRC_CONNECTED")]
    if core:
        tp_err = ((payload_res or {}).get("throughput") or {}).get("error", "")
        tp_suffix = f" ({tp_err})" if tp_err else ""
        order = [("NG setup", "NG setup with AMF did not complete")] + order + [
            ("registration", "the UE did not receive Registration Accept"),
            ("PDU session (UE)", "the UE did not receive PDU Session Establishment Accept"),
            ("PDU session (gNB)", "the gNB did not complete PDU Session Resource Setup"),
            ("UE tunnel", "oaitun_ue1 was not configured"),
            ("ping", "ICMP ping over oaitun_ue1 failed"),
            ("UL payload", f"UL payload transfer failed{tp_suffix}"),
            ("DL payload", f"DL payload transfer failed{tp_suffix}"),
        ]
    order.append(("0 HARQ failures", harq_reason))
    for name, reason in order:
        if not reached.get(name):
            return reason
    return "checks failed"


def _failure(text):
    """Return the message that explains why the gNB refused to start or why the UE died."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for index in range(len(lines) - 1, -1, -1):
        if "OCUDU ERROR" not in lines[index]:
            continue
        details = [line for line in lines[index + 1:index + 3]
                   if "Warning:" not in line and not line.startswith("At ")]
        return " ".join([lines[index]] + details[:1])
    if "Exiting execution" in text or "Assertion" in text:
        marker = max(text.rfind("Exiting execution"), text.rfind("Assertion"))
        head = [line.strip() for line in text[:marker].splitlines() if line.strip()]
        return "nrUE aborted: " + " ".join(head[-2:])
    return ""


def verdict(row, out_dir, started, stop_codes, derived, cell, run_spec, note="",
            core=False, payload_res=None):
    gnb_text = read(out_dir / "gnb.log") + read(out_dir / "gnb.stdout")
    du_text = read(out_dir / "du.log") + read(out_dir / "du.stdout")
    cu_text = read(out_dir / "cu.log") + read(out_dir / "cu.stdout")
    ue_text = read(out_dir / "ue.log")
    harq = payload.harq_stats(gnb_text + du_text, ue_text)
    reached = milestones(gnb_text + du_text, cu_text, ue_text, core=core,
                         payload_res=payload_res, harq=harq)
    checks = {
        "RRC setup": reached["RRC setup"],
        "RRC connected": reached["RRC connected"],
        "0 HARQ failures": reached["0 HARQ failures"],
    }
    if core:
        for key in ("NG setup", "registration", "PDU session (UE)", "PDU session (gNB)",
                    "UE tunnel", "ping", "UL payload", "DL payload"):
            checks[key] = reached[key]
    fatal = _failure(gnb_text + du_text + cu_text) or _failure(ue_text)
    if fatal:
        state = "FAIL"
        reason = fatal
    elif not started:
        state = "FAIL"
        reason = "the gNB did not activate a cell"
    elif derived is None:
        state = "FAIL"
        reason = "could not parse cell parameters from gNB output"
    elif not all(code == 0 for code in stop_codes if code is not None):
        state = "FAIL"
        reason = f"unexpected exit codes {stop_codes}"
    elif all(checks.values()):
        state = "PASS"
        reason = ""
    else:
        state = "INCOMPLETE"
        reason = _incomplete(reached, core=core, payload_res=payload_res, harq=harq)
    out = {
        "case": row["name"], "files": row["files"], "kind": row["kind"], "note": row["note"],
        "state": state, "reason": reason or note, "checks": checks, "milestones": reached,
        "harq": harq, "derived": derived, "cell": cell, "run": run_spec, "exit_codes": stop_codes,
    }
    if core:
        out["core"] = True
        out["payload"] = payload_res
    return out


def _observe_ue(procs, out_dir, duration, core=False, payload_duration=3.0,
                container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    """Wait for the UE window; in core mode, run bi-directional payload once TUN is up."""
    deadline = time.monotonic() + duration
    if not core:
        while time.monotonic() < deadline and all(proc.alive() for proc in procs):
            time.sleep(0.2)
        return None
    ue_log = out_dir / "ue.log"
    tun = None
    while time.monotonic() < deadline and all(proc.alive() for proc in procs):
        tun = payload.parse_ue_tun(read(ue_log))
        if tun is not None:
            break
        time.sleep(0.2)
    if tun is None or not all(proc.alive() for proc in procs):
        return None
    ifname, ue_ip = tun
    time.sleep(0.5)
    result = payload.exercise(ue_ip, ifname, duration=payload_duration,
                              container=container, tool=payload_tool)
    time.sleep(0.5)
    return result


def _core_overlay():
    return yaml.safe_load(read(CORE_CONFIG))


def run_cell(row, plan, out_dir, duration, core=False, payload_duration=3.0,
             container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    """One gNB process with the whole cell configuration of the case."""
    ports = free_ports(plan["tx_antennas"] + plan["rx_antennas"])
    gnb_tx = ports[:plan["tx_antennas"]]
    ue_tx = ports[plan["tx_antennas"]:]
    overlay = _core_overlay() if core else None
    config = derive.runnable_config(plan["config"], plan["srate"], gnb_tx, ue_tx, out_dir,
                                    no_core=not core, core_overlay=overlay)
    derive.dump(config, out_dir / "gnb.yml")
    procs = [Proc([str(BUILD / "apps/gnb/gnb"), "-c", "gnb.yml"], out_dir, out_dir / "gnb.stdout")]
    derived, cell, started, payload_res = None, None, False, None
    try:
        started = wait_for(procs, "Cell pci=")
        if started:
            wait_for(procs, "SSB derived parameters", timeout=10.0, files=[out_dir / "gnb.log"])
            cells = derive.parse_cells(read(out_dir / "gnb.stdout"), read(out_dir / "gnb.log"))
            if cells:
                cell = derive.complete(cells[0], plan["target"])
                derived = derive.ue_args(cell)
                ue = Proc(ue_command(derived, plan["three_quarter"], {"ue_tx": ue_tx, "gnb_tx": gnb_tx}),
                          out_dir, out_dir / "ue.log",
                          env={"LD_LIBRARY_PATH": str(UE_BIN.parent)})
                procs.append(ue)
                payload_res = _observe_ue(procs, out_dir, duration, core=core,
                                          payload_duration=payload_duration,
                                          container=container, payload_tool=payload_tool)
    finally:
        stop_codes = [proc.stop() for proc in reversed(procs)]
    return verdict(row, out_dir, started, stop_codes, derived, cell, spec(plan),
                   core=core, payload_res=payload_res)


def run_split(row, plan, out_dir, duration, core=False, payload_duration=3.0,
              container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    """CU and DU as separate processes, F1 over loopback."""
    ports = free_ports(plan["tx_antennas"] + plan["rx_antennas"])
    gnb_tx = ports[:plan["tx_antennas"]]
    ue_tx = ports[plan["tx_antennas"]:]
    cu_config = copy.deepcopy(next(config for name, config in plan["configs"].items() if name == "cu.yml"))
    du_source = next(config for config in plan["configs"].values() if "cell_cfg" in config)
    # The CU owns the core interface, so the DU configuration carries no CU-CP section.
    du_config = derive.runnable_config(du_source, plan["srate"], gnb_tx, ue_tx, out_dir,
                                       log_name="du.log", no_core=False)
    # The DU application knows the MAC/F1 captures, not the NGAP/XnAP ones.
    du_config["pcap"] = {"mac_enable": False, "mac_filename": f"{out_dir}/mac.pcap",
                         "f1ap_enable": False, "f1ap_filename": f"{out_dir}/f1ap.pcap",
                         "f1u_enable": False, "f1u_filename": f"{out_dir}/f1u.pcap"}
    if core:
        cu_config = derive.apply_core_overlay(cu_config, _core_overlay())
    else:
        cu_config.setdefault("cu_cp", {}).setdefault("amf", {})["no_core"] = True
        cu_config["cu_cp"]["request_pdu_session_timeout"] = 1
        cu_config["cu_cp"]["inactivity_timer"] = 1
    cu_config["log"] = {"filename": f"{out_dir}/cu.log", "all_level": "info"}
    cu_config["pcap"] = {"ngap_enable": False, "ngap_filename": f"{out_dir}/ngap.pcap"}
    derive.dump(cu_config, out_dir / "cu.yml")
    derive.dump(du_config, out_dir / "du.yml")
    procs = [Proc([str(BUILD / "apps/cu/ocu"), "-c", "cu.yml"], out_dir, out_dir / "cu.stdout")]
    derived, cell, started, payload_res = None, None, False, None
    try:
        if wait_for(procs, "F1", timeout=STARTUP_TIMEOUT, files=[out_dir / "cu.log"]) and procs[0].alive():
            procs.append(Proc([str(BUILD / "apps/du/odu"), "-c", "du.yml"], out_dir, out_dir / "du.stdout"))
            started = wait_for(procs, "Cell pci=")
            if started:
                wait_for(procs, "SSB derived parameters", timeout=10.0, files=[out_dir / "du.log"])
                cells = derive.parse_cells(read(out_dir / "du.stdout"), read(out_dir / "du.log"))
                if cells:
                    cell = derive.complete(cells[0], plan["target"])
                    derived = derive.ue_args(cell)
                    procs.append(Proc(ue_command(derived, plan["three_quarter"],
                                                 {"ue_tx": ue_tx, "gnb_tx": gnb_tx}),
                                      out_dir, out_dir / "ue.log",
                                      env={"LD_LIBRARY_PATH": str(UE_BIN.parent)}))
                    payload_res = _observe_ue(procs, out_dir, duration, core=core,
                                              payload_duration=payload_duration,
                                              container=container, payload_tool=payload_tool)
    finally:
        stop_codes = [proc.stop() for proc in reversed(procs)]
    return verdict(row, out_dir, started, stop_codes, derived, cell, spec(plan),
                   core=core, payload_res=payload_res)


def run_case(row, out_dir, duration, core=False, payload_duration=3.0,
             container=payload.DEFAULT_CONTAINER, payload_tool="auto"):
    out_dir.mkdir(parents=True, exist_ok=False)
    plan = cases.plan(row)
    if "error" in plan:
        return {"case": row["name"], "files": row["files"], "kind": row["kind"], "note": row["note"],
                "state": "SKIP", "reason": plan["error"], "checks": {}, "milestones": {},
                "derived": None, "cell": None, "exit_codes": []}
    runner = run_split if row["kind"] == "split" else run_cell
    return runner(row, plan, out_dir, duration, core=core, payload_duration=payload_duration,
                  container=container, payload_tool=payload_tool)


def _detail(item):
    if item["state"] == "PASS" and item.get("payload"):
        return payload.format_summary(item["payload"]) or item["note"]
    return item["reason"] or item["note"]


def report(verdicts, out_dir):
    lines = ["| case | configuration | cell | state | detail |", "|---|---|---|---|---|"]
    for item in verdicts:
        files = ", ".join(f"`{name}`" for name in item["files"])
        run = item.get("run") or {}
        cell = (f"n{run['band']} {run['bandwidth_mhz']} MHz / {run['scs_khz']} kHz / "
                f"{run['antennas']} / {run['srate']} Msps") if run.get("band") else "-"
        detail = payload.format_summary(item.get("payload")) if item["state"] == "PASS" and item.get("payload") else (item["reason"] or "-")
        lines.append(f"| `{item['case']}` | {files} | {cell} | {item['state']} | "
                     f"{detail.splitlines()[0][:160]} |")
    summary = {}
    for item in verdicts:
        summary[item["state"]] = summary.get(item["state"], 0) + 1
    summary_lines = [f"{item['state']} {item['case']}: {_detail(item)}"
                     for item in verdicts]
    totals = "Totals: " + ", ".join(f"{key} {value}" for key, value in sorted(summary.items()))
    text = ["# Configuration matrix: full-cell configurations of the OCUDU snapshot", ""]
    text += summary_lines + ["", totals, ""] + lines
    (out_dir / "matrix.md").write_text("\n".join(text) + "\n")
    return summary_lines + ["", totals]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default="", help="comma separated case names or file stems")
    parser.add_argument("--kind", default="", help="only run cases of this kind")
    parser.add_argument("--core", action="store_true",
                        help="attach each case to the local Open5GS 5GC and run bi-directional user-plane payload")
    parser.add_argument("--duration", type=float, default=None,
                        help="UE observation / attach timeout in seconds (default: 12, or 20 with --core)")
    parser.add_argument("--payload-duration", type=float,
                        default=float(os.getenv("PAYLOAD_DURATION", 3.0)),
                        help="seconds per direction (UL, then DL) for user-plane throughput in --core mode")
    parser.add_argument("--payload-tool", choices=("auto", "iperf3", "python"),
                        default=os.getenv("PAYLOAD_TOOL", "auto"),
                        help="throughput tool for --core mode (default: auto = iperf3 if installed, else python-tcp)")
    parser.add_argument("--container", default=payload.DEFAULT_CONTAINER,
                        help="Open5GS Docker container name for --core payload server")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--record", type=Path, default=None,
                        help="write the verdicts of this run to a JSON file")
    parser.add_argument("--list", action="store_true", help="list the case inventory and exit")
    opts = parser.parse_args()

    if opts.duration is None:
        default_dur = 20.0 if opts.core else 12.0
        opts.duration = float(os.getenv("DURATION", default_dur))

    rows = cases.inventory()
    if opts.list:
        for row in rows:
            print(f"{row['kind']:6s} {row['name']:26s} {', '.join(row['files']):42s} {row['note']}")
        return 0
    if opts.kind:
        rows = [row for row in rows if row["kind"] == opts.kind]
    if opts.cases:
        wanted = {name.strip() for name in opts.cases.split(",") if name.strip()}
        rows = [row for row in rows
                if row["name"] in wanted or wanted & {Path(name).stem for name in row["files"]}]
    if not rows:
        print("no case selected", file=sys.stderr)
        return 2

    if opts.core:
        ready, err = link.core_status()
        if not ready:
            print(err, file=sys.stderr)
            return 2
        cap_ok, cap_err = payload.check_ue_caps(UE_BIN)
        if not cap_ok:
            print(cap_err, file=sys.stderr)
            return 2

    with Path(__file__).open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        opts.out.mkdir(parents=True, exist_ok=True)
        verdicts = []
        for row in rows:
            if row["kind"] == "skip":
                # Account for the file in the report, but do not start anything.
                verdicts.append({"case": row["name"], "files": row["files"], "kind": "skip",
                                 "note": row["note"], "state": "SKIP", "reason": row["note"],
                                 "checks": {}, "milestones": {}, "derived": None,
                                 "cell": None, "exit_codes": []})
                print(f"-- {row['name']}: SKIP", flush=True)
                continue
            print(f"== {row['name']} ({', '.join(row['files'])})", flush=True)
            out_dir = opts.out / row["name"]
            if out_dir.exists():
                shutil.rmtree(out_dir)
            item = run_case(row, out_dir, opts.duration, core=opts.core,
                            payload_duration=opts.payload_duration,
                            container=opts.container, payload_tool=opts.payload_tool)
            (out_dir / "verdict.json").write_text(json.dumps(item, indent=2) + "\n")
            verdicts.append(item)
            print(f"   {item['state']}: {_detail(item)}", flush=True)
            if opts.core:
                # Let Open5GS finish releasing the previous gNB/UE context before the next case.
                time.sleep(1.0)
        for line in report(verdicts, opts.out):
            print(line, flush=True)
        if opts.record:
            opts.record.parent.mkdir(parents=True, exist_ok=True)
            opts.record.write_text(json.dumps({"cases": verdicts}, indent=2) + "\n")
    failed = [item for item in verdicts if item["state"] not in ("PASS", "SKIP")]
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
