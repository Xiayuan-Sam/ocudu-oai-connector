#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Run one isolated OCUDU/OAI link. Only stop the processes we started."""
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

ROOT = Path(__file__).resolve().parent
BUILD = Path(os.getenv("OCUDU_BUILD", ROOT.parent / "build/ocudu")).resolve()


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def run(folder, duration, args=()):
    with Path(__file__).open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _run(folder, duration, args)


def _run(folder, duration, args):
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    # Two loopback ports keep concurrent links apart; the peer must mirror them.
    with socket.socket() as dl, socket.socket() as ul:
        for sock in (dl, ul):
            sock.bind(("127.0.0.1", 0))
        down, up = dl.getsockname()[1], ul.getsockname()[1]
    config = read(ROOT / "configs/gnb_zmq_n78_20mhz.yml").replace("/tmp/gnb_zmq", str(folder / "gnb"))
    config = config.replace(":2000,", f":{down},").replace(":2001\n", f":{up}\n")
    (folder / "gnb.yml").write_text(config)
    settings = dict(os.environ, ZMQ_UL_PORT=str(up), ZMQ_DL_PORT=str(down))
    procs = []

    def launch(cmd, name):
        with (folder / name).open("w") as out:
            procs.append(subprocess.Popen(cmd, cwd=folder, stdout=out, stderr=subprocess.STDOUT,
                                          env=settings, start_new_session=True))

    try:
        launch([BUILD / "apps/gnb/gnb", "-c", "gnb.yml"], "gnb.stdout")
        time.sleep(2)
        if procs[0].poll() is None:
            launch([ROOT / "scripts/run_ue.sh", *args], "ue.log")
            end = time.monotonic() + duration
            while time.monotonic() < end and all(p.poll() is None for p in procs):
                time.sleep(.1)
    finally:
        state = [p.poll() for p in procs]
        # Give the UE a moment to leave RRC and flush its log before escalating.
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


if __name__ == "__main__":
    work = Path(tempfile.mkdtemp(prefix="zmq-")) / "link"
    print(f"Logs in {work}", flush=True)
    live = run(work, float(os.getenv("DURATION", 30)), args=sys.argv[1:])
    ue, gnb = read(work / "ue.log"), read(work / "gnb.log")
    for line in (ue + "\n" + gnb).splitlines():
        if re.search(r"RRC_CONNECTED|RRC Setup Procedure|PUSCH:|Assertion", line):
            print(line)
    checks = [("RRC setup (gNB)", '"RRC Setup Procedure" finished successfully' in gnb),
              ("RRC connected (UE)", "NR_RRC_CONNECTED" in ue)]
    for name, passed in checks:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    ok = live and all(passed for _, passed in checks)
    print("PASS" if ok else "INCOMPLETE")
    sys.exit(0 if ok else 1)
