#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Run one isolated OCUDU/OAI link. Only stop the processes we started."""
import argparse
import errno
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time

import yaml

import payload

ROOT = Path(__file__).resolve().parent
BUILD = Path(os.getenv("OCUDU_BUILD", ROOT.parent / "build/ocudu")).resolve()
UE_BIN = Path(os.getenv("UE_BIN", ROOT.parent / "build/oai/nr-uesoftmodem")).resolve()
BASE_CONFIG = ROOT / "configs/gnb_zmq_n78_20mhz.yml"
CORE_CONFIG = ROOT / "configs/gnb_zmq_with_core.yml"
STARTUP_TIMEOUT = 25.0


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def prepare_configs(folder, down, up, core=False):
    """Write isolated gNB config files into `folder` using structured YAML."""
    folder = Path(folder)
    base = yaml.safe_load(read(BASE_CONFIG))
    base.setdefault("ru_sdr", {})["device_args"] = (
        f"tx_port=tcp://127.0.0.1:{down},rx_port=tcp://127.0.0.1:{up}"
    )
    base.setdefault("log", {})["filename"] = str(folder / "gnb.log")
    for key in ("mac_filename", "ngap_filename"):
        if key in base.get("pcap", {}):
            base["pcap"][key] = base["pcap"][key].replace("/tmp/gnb_zmq", str(folder / "gnb"))
    (folder / "gnb.yml").write_text(yaml.safe_dump(base, sort_keys=False))
    files = ["gnb.yml"]
    if core:
        # The overlay keeps the radio and cell configuration and only enables
        # the AMF and NG-U path, so the ZMQ ports above are left untouched.
        overlay = yaml.safe_load(read(CORE_CONFIG))
        if "ngap_filename" in overlay.get("pcap", {}):
            overlay["pcap"]["ngap_filename"] = overlay["pcap"]["ngap_filename"].replace(
                "/tmp/gnb_zmq", str(folder / "gnb")
            )
        (folder / "core.yml").write_text(yaml.safe_dump(overlay, sort_keys=False))
        files.append("core.yml")
    return files


def wait_for_cell(proc, log_path, timeout=STARTUP_TIMEOUT):
    """Wait until the gNB announces an active cell, or exits, or times out."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if "Cell pci=" in read(log_path):
            return True
        if proc.poll() is not None:
            return "Cell pci=" in read(log_path)
        time.sleep(0.2)
    return "Cell pci=" in read(log_path)


def run(folder, duration, args=(), core=False, payload_duration=3.0,
        payload_tool="auto", container=payload.DEFAULT_CONTAINER):
    with Path(__file__).open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _run(folder, duration, args, core, payload_duration, payload_tool, container)


def _run(folder, duration, args, core, payload_duration, payload_tool, container):
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    # Two loopback ports keep concurrent links apart; the peer must mirror them.
    with socket.socket() as dl, socket.socket() as ul:
        for sock in (dl, ul):
            sock.bind(("127.0.0.1", 0))
        down, up = dl.getsockname()[1], ul.getsockname()[1]
    configs = prepare_configs(folder, down, up, core=core)
    gnb = ["stdbuf", "-oL", str(BUILD / "apps/gnb/gnb")]
    for cfg in configs:
        gnb.extend(["-c", cfg])
    settings = dict(os.environ, ZMQ_UL_PORT=str(up), ZMQ_DL_PORT=str(down))
    procs = []

    def launch(cmd, name):
        with (folder / name).open("w") as out:
            procs.append(subprocess.Popen(cmd, cwd=folder, stdout=out, stderr=subprocess.STDOUT,
                                          env=settings, start_new_session=True))

    try:
        launch(gnb, "gnb.stdout")
        if wait_for_cell(procs[0], folder / "gnb.stdout") and procs[0].poll() is None:
            launch([ROOT / "scripts/run_ue.sh", *args], "ue.log")
            end = time.monotonic() + duration
            if not core:
                while time.monotonic() < end and all(p.poll() is None for p in procs):
                    time.sleep(.1)
            else:
                tun = None
                while time.monotonic() < end and all(p.poll() is None for p in procs):
                    tun = payload.parse_ue_tun(read(folder / "ue.log"))
                    if tun is not None:
                        break
                    time.sleep(.2)
                if tun is not None and all(p.poll() is None for p in procs):
                    time.sleep(.5)
                    res = payload.exercise(tun[1], tun[0], duration=payload_duration,
                                           container=container, tool=payload_tool)
                    (folder / "payload.json").write_text(json.dumps(res, indent=2) + "\n")
                    time.sleep(.5)
    finally:
        state = [p.poll() for p in procs]
        # Give the UE a moment to leave RRC and, with a core, to deregister.
        started = time.monotonic()
        forced = []
        for sig, timeout in ((signal.SIGTERM, 8), (signal.SIGKILL, 2)):
            deadline = time.monotonic() + timeout
            for p in reversed(procs):
                if p.poll() is None:
                    try:
                        os.killpg(p.pid, sig)
                        if sig == signal.SIGKILL:
                            forced.append(p.pid)
                    except ProcessLookupError:
                        pass
            for p in procs:
                try:
                    p.wait(timeout=max(0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    pass
        exits = [p.poll() for p in procs]
        status = dict(before_stop=state, exits=exits, forced=forced, stop_seconds=round(time.monotonic() - started, 3))
        (folder / "process.json").write_text(json.dumps(status))
    return healthy(status)


def healthy(status):
    return status.get("before_stop") == [None, None] and status.get("exits") == [0, 0] and not status.get("forced")


def core_status():
    """Return (ready, error_message) by probing the AMF SCTP endpoint."""
    amf = yaml.safe_load(read(CORE_CONFIG))["cu_cp"]["amf"]
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_SCTP) as sctp:
            sctp.settimeout(2)
            sctp.connect((amf["addrs"], amf["port"]))
        return True, ""
    except OSError as exc:
        if exc.errno in (errno.EPROTONOSUPPORT, errno.EAFNOSUPPORT):
            return False, "SCTP is not supported by this kernel; load the sctp module"
        return False, "AMF not reachable; start the 5GC with: bash src/scripts/5gc.sh up"


def core_ready():
    """Return True when the AMF in the core overlay accepts an SCTP association."""
    return core_status()[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run one OCUDU/OAI link and check the result.")
    parser.add_argument("--core", action="store_true",
                        help="attach to the local 5GC (src/configs/gnb_zmq_with_core.yml, see src/scripts/5gc.sh)")
    parser.add_argument("--duration", type=float, default=float(os.getenv("DURATION", 30)),
                        help="UE observation / attach timeout in seconds")
    parser.add_argument("--payload-duration", type=float,
                        default=float(os.getenv("PAYLOAD_DURATION", 3.0)),
                        help="seconds per direction (UL, then DL) for --core payload")
    parser.add_argument("--payload-tool", choices=("auto", "iperf3", "python"),
                        default=os.getenv("PAYLOAD_TOOL", "auto"),
                        help="throughput tool for --core mode")
    parser.add_argument("--container", default=payload.DEFAULT_CONTAINER,
                        help="Open5GS Docker container name for --core payload server")
    opts, ue_args = parser.parse_known_args()
    if opts.core:
        ready, err = core_status()
        if not ready:
            print(err, file=sys.stderr)
            sys.exit(2)
        cap_ok, cap_err = payload.check_ue_caps(UE_BIN)
        if not cap_ok:
            print(cap_err, file=sys.stderr)
            sys.exit(2)

    work = Path(tempfile.mkdtemp(prefix="zmq-")) / "link"
    print(f"Logs in {work}", flush=True)
    live = run(work, opts.duration, args=ue_args, core=opts.core,
               payload_duration=opts.payload_duration,
               payload_tool=opts.payload_tool, container=opts.container)
    ue, gnb = read(work / "ue.log"), read(work / "gnb.log")
    for line in (ue + "\n" + gnb).splitlines():
        if re.search(r"RRC_CONNECTED|RRC Setup Procedure|Registration Accept|PDU Session"
                     r"|NG Setup Procedure|PUSCH:|Assertion", line):
            print(line)

    # RRC + 0 HARQ failures without a core; with one, NAS, N2/N3 and user plane must work too.
    harq = payload.harq_stats(gnb, ue)
    checks = [("RRC setup (gNB)", '"RRC Setup Procedure" finished successfully' in gnb),
              ("RRC connected (UE)", "NR_RRC_CONNECTED" in ue),
              ("0 HARQ failures", harq["ok"])]
    payload_res = json.loads(read(work / "payload.json")) if (work / "payload.json").exists() else None
    if opts.core:
        ping = (payload_res or {}).get("ping") or {}
        tp = (payload_res or {}).get("throughput") or {}
        checks += [("NG setup (gNB/AMF)", '"NG Setup Procedure" finished successfully' in gnb),
                   ("registration accept (UE)", "Received Registration Accept" in ue),
                   ("PDU session accept (UE)", "PDU Session Establishment Accept" in ue),
                   ("PDU session setup (gNB)", '"PDU Session Resource Setup Procedure" finished successfully' in gnb),
                   ("UE tunnel", payload.parse_ue_tun(ue) is not None),
                   ("ping (bi-dir ICMP)", bool(ping.get("ok"))),
                   ("UL payload", int(tp.get("ul_bytes", 0)) > 0),
                   ("DL payload", int(tp.get("dl_bytes", 0)) > 0)]
    for name, passed in checks:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    if not harq["ok"]:
        print("HARQ:", payload.format_harq_failures(harq))
    if payload_res:
        print("data path:", payload.format_summary(payload_res))
    ok = live and all(passed for _, passed in checks)
    print("PASS" if ok else "INCOMPLETE")
    sys.exit(0 if ok else 1)
