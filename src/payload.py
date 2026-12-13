#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Bi-directional user-plane payload checks (ping + iperf3/TCP) for 5GC core mode."""

import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import time

DEFAULT_CONTAINER = os.getenv("CORE_CONTAINER", "open5gs_5gc")
DEFAULT_PORT = 5201

_TUN_RE = re.compile(
    r"TUN Interface\s+(?P<ifname>\S+)\s+successfully configured,\s*IPv4\s+(?P<ip>\d+\.\d+\.\d+\.\d+)"
)
_PING_STATS_RE = re.compile(
    r"(?P<tx>\d+)\s+packets transmitted,\s+(?P<rx>\d+)\s+received.*?,\s*(?P<loss>[\d.]+)%\s+packet loss"
)
_PING_RTT_RE = re.compile(
    r"rtt min/avg/max/mdev\s*=\s*(?P<min>[\d.]+)/(?P<avg>[\d.]+)/(?P<max>[\d.]+)/"
)
_UE_DL_HARQ_RE = re.compile(r"DL harq:\s*(\d+(?:/\d+)+)")
_UE_UL_HARQ_RE = re.compile(r"UL harq:\s*(\d+(?:/\d+)+)")
_PUSCH_KO_RE = re.compile(r"PUSCH:.*\bcrc=KO\b")
_PUSCH_LINE_RE = re.compile(r"PUSCH:\s*rnti=(0x[0-9a-f]+)\b.*\bcrc=(OK|KO)\b.*\bsinr=([^\s]+)dB")
_CG_SCHED_RNTI_RE = re.compile(r"\[SCHED\s*\].*?\bUL:.*\brnti=(0x[0-9a-f]+)\b.*\bss_id=0\b.*\bk2=0\b")
_RRC_RECONF_COMPLETE_RE = re.compile(r"DCCH UL rrcReconfigurationComplete")
_RRC_RELEASE_RE = re.compile(r'DCCH DL rrcRelease|proc="UE Delete": Procedure started')
_DTX_SINRS = frozenset({"inf", "-inf", "nan", "-nan"})
_HARQ_DISCARD_RE = re.compile(r"Discarding (?:UL|DL) HARQ process TB")
_PHY_NACK_RE = re.compile(r"\[PHY\s*\].*?\back=[01]*0")

# One-shot bi-directional TCP server run inside the Open5GS container when iperf3
# is unavailable on the host. Accepts two sequential connections on (bind_ip, port):
#   1. UL: reads until client closes write side, replies with JSON {"ul_bytes", "ul_seconds"}
#   2. DL: streams payload for `duration` seconds, then closes cleanly.
_PY_SERVER_SCRIPT = r"""
import json, socket, sys, time
bind_ip, port, duration = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.settimeout(max(15.0, duration * 4))
srv.bind((bind_ip, port))
srv.listen(4)
print("READY", flush=True)
try:
    # 1. UL: receive from UE
    conn, _ = srv.accept()
    conn.settimeout(max(10.0, duration * 3))
    t0 = time.monotonic()
    total = 0
    while True:
        chunk = conn.recv(65536)
        if not chunk:
            break
        total += len(chunk)
    dt = max(time.monotonic() - t0, 1e-6)
    conn.sendall(json.dumps({"ul_bytes": total, "ul_seconds": dt}).encode() + b"\n")
    conn.close()

    # 2. DL: send to UE
    conn, _ = srv.accept()
    conn.settimeout(max(10.0, duration * 3))
    buf = b"D" * 32768
    end = time.monotonic() + duration
    while time.monotonic() < end:
        conn.sendall(buf)
    conn.shutdown(socket.SHUT_WR)
    conn.close()
finally:
    srv.close()
"""


def parse_ue_tun(ue_text):
    """Extract (ifname, ipv4) from the nrUE log once the TUN interface is up."""
    matches = list(_TUN_RE.finditer(ue_text))
    if not matches:
        return None
    m = matches[-1]
    return m.group("ifname"), m.group("ip")


def peer_ip(ue_ip):
    """Return the Open5GS ogstun address in the UE's /24 subnet (e.g. 10.45.1.2 -> 10.45.1.1)."""
    parts = ue_ip.split(".")
    if len(parts) != 4:
        raise ValueError(f"invalid IPv4 address: {ue_ip}")
    return ".".join(parts[:3] + ["1"])


def check_ue_caps(ue_bin):
    """Return (ok, message) verifying that nr-uesoftmodem can create oaitun_ue1."""
    if os.geteuid() == 0:
        return True, ""
    getcap = shutil.which("getcap") or "/usr/sbin/getcap"
    if not Path(getcap).exists():
        return True, ""
    proc = subprocess.run([getcap, str(ue_bin)], capture_output=True, text=True)
    if "cap_net_admin" in proc.stdout:
        return True, ""
    return False, (
        f"{ue_bin} lacks cap_net_admin (needed for oaitun_ue1); run:\n"
        f"  sudo setcap cap_net_admin,cap_net_raw+ep {ue_bin}"
    )


def parse_ping(output):
    """Parse GNU/iputils ping stdout into structured metrics."""
    stats = _PING_STATS_RE.search(output)
    if not stats:
        return {"ok": False, "transmitted": 0, "received": 0, "loss_percent": 100.0, "rtt_ms": None}
    tx = int(stats.group("tx"))
    rx = int(stats.group("rx"))
    loss = float(stats.group("loss"))
    rtt_match = _PING_RTT_RE.search(output)
    rtt = None
    if rtt_match:
        rtt = {
            "min": float(rtt_match.group("min")),
            "avg": float(rtt_match.group("avg")),
            "max": float(rtt_match.group("max")),
        }
    return {"ok": tx > 0 and rx == tx, "transmitted": tx, "received": rx,
            "loss_percent": loss, "rtt_ms": rtt}


def run_ping(ifname, target_ip, count=3, timeout=3):
    """Send ICMP echo requests out `ifname` toward `target_ip`."""
    cmd = ["ping", "-I", ifname, "-c", str(count), "-W", str(timeout), "-i", "0.2", target_ip]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=count * timeout + 5)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "transmitted": count, "received": 0, "loss_percent": 100.0,
                "rtt_ms": None, "error": str(exc), "command": " ".join(cmd)}
    res = parse_ping(proc.stdout)
    res["command"] = " ".join(cmd)
    if not res["ok"] and proc.stderr.strip():
        res["error"] = proc.stderr.strip()
    return res


def parse_iperf3(output, reverse=False):
    """Extract (bytes, mbps) from `iperf3 -J` JSON output."""
    data = json.loads(output)
    if "error" in data:
        raise ValueError(data["error"])
    end = data.get("end", {})
    summary = end.get("sum_received") or end.get("sum_sent") or end.get("sum") or {}
    if not reverse and end.get("sum_received"):
        summary = end["sum_received"]
    elif reverse and end.get("sum_received"):
        summary = end["sum_received"]
    nbytes = int(summary.get("bytes", 0))
    bps = float(summary.get("bits_per_second", 0.0))
    return nbytes, round(bps / 1e6, 3)


def _container_has(container, binary):
    if not shutil.which("docker"):
        return False
    proc = subprocess.run(
        ["docker", "exec", container, "sh", "-c", f"command -v {binary} >/dev/null"],
        capture_output=True,
    )
    return proc.returncode == 0


def _iperf3_error(stdout, stderr):
    """Extract a concise error message from failed `iperf3 -J` output."""
    try:
        data = json.loads(stdout)
        if data.get("error"):
            return str(data["error"]).strip()
    except (ValueError, TypeError):
        pass
    return (stderr or stdout).strip()[:200]


def _run_iperf3_one(ue_ip, target_ip, ifname, duration, container, port, reverse):
    """Run one direction (UL or DL) against a fresh one-shot `iperf3 -s -1` in `container`."""
    srv_cmd = ["docker", "exec", container, "iperf3", "-s", "-1", "-B", target_ip, "-p", str(port)]
    with subprocess.Popen(srv_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as srv:
        try:
            time.sleep(0.5)
            if srv.poll() is not None:
                out = srv.stdout.read() if srv.stdout else ""
                raise RuntimeError(f"iperf3 server exited: {out.strip()}")
            dur = str(max(1, int(round(duration))))
            cmd = ["iperf3", "-c", target_ip, "-B", ue_ip, "-p", str(port),
                   "-t", dur, "--connect-timeout", "8000", "-J"]
            if ifname:
                cmd += ["--bind-dev", ifname]
            if reverse:
                cmd.append("-R")
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=duration + 20)
            if proc.returncode != 0:
                raise RuntimeError(_iperf3_error(proc.stdout, proc.stderr))
            return parse_iperf3(proc.stdout, reverse=reverse)
        finally:
            if srv.poll() is None:
                srv.terminate()
                try:
                    srv.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    srv.kill()
            subprocess.run(
                ["docker", "exec", container, "sh", "-c",
                 f"pkill -f 'iperf3 -s -1 -B {target_ip} -p {port}' 2>/dev/null || true"],
                capture_output=True,
            )


def _run_iperf3(ue_ip, target_ip, ifname, duration, container, port):
    """Run UL then DL (`-R`) iperf3 against fresh one-shot servers inside `container`."""
    ul_bytes, ul_mbps = 0, 0.0
    try:
        ul_bytes, ul_mbps = _run_iperf3_one(ue_ip, target_ip, ifname, duration, container, port, reverse=False)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "tool": "iperf3", "ul_bytes": 0, "ul_mbps": 0.0,
                "dl_bytes": 0, "dl_mbps": 0.0, "error": f"UL iperf3 failed: {exc}"}
    try:
        dl_bytes, dl_mbps = _run_iperf3_one(ue_ip, target_ip, ifname, duration, container, port + 1, reverse=True)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "tool": "iperf3", "ul_bytes": ul_bytes, "ul_mbps": ul_mbps,
                "dl_bytes": 0, "dl_mbps": 0.0, "error": f"DL iperf3 failed: {exc}"}
    return {
        "ok": ul_bytes > 0 and dl_bytes > 0,
        "tool": "iperf3",
        "ul_bytes": ul_bytes,
        "ul_mbps": ul_mbps,
        "dl_bytes": dl_bytes,
        "dl_mbps": dl_mbps,
    }


def _connect_bound(ue_ip, ifname, target_ip, port, timeout=5.0):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    if ifname and hasattr(socket, "SO_BINDTODEVICE"):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, ifname.encode() + b"\0")
    sock.bind((ue_ip, 0))
    sock.connect((target_ip, port))
    return sock


def run_python_tcp_client(ue_ip, target_ip, ifname, duration, port):
    """Run UL then DL bulk TCP transfer against a `_PY_SERVER_SCRIPT` listener."""
    timeout = max(10.0, duration * 3)
    # 1. UL transfer: host (UE) -> target (5GC)
    with _connect_bound(ue_ip, ifname, target_ip, port, timeout=timeout) as sock:
        buf = b"U" * 32768
        end = time.monotonic() + duration
        while time.monotonic() < end:
            sock.sendall(buf)
        sock.shutdown(socket.SHUT_WR)
        reply = b""
        while not reply.endswith(b"\n"):
            chunk = sock.recv(4096)
            if not chunk:
                break
            reply += chunk
        ack = json.loads(reply.decode())
        ul_bytes = int(ack["ul_bytes"])
        ul_sec = max(float(ack["ul_seconds"]), 1e-6)
        ul_mbps = round(ul_bytes * 8.0 / ul_sec / 1e6, 3)

    # 2. DL transfer: target (5GC) -> host (UE)
    with _connect_bound(ue_ip, ifname, target_ip, port, timeout=timeout) as sock:
        t0 = time.monotonic()
        dl_bytes = 0
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            dl_bytes += len(chunk)
        dl_sec = max(time.monotonic() - t0, 1e-6)
        dl_mbps = round(dl_bytes * 8.0 / dl_sec / 1e6, 3)

    return {
        "ok": ul_bytes > 0 and dl_bytes > 0,
        "tool": "python-tcp",
        "ul_bytes": ul_bytes,
        "ul_mbps": ul_mbps,
        "dl_bytes": dl_bytes,
        "dl_mbps": dl_mbps,
    }


def _run_python_tcp(ue_ip, target_ip, ifname, duration, container, port):
    """Start the Python TCP server in `container` and run UL + DL from the host."""
    srv_cmd = ["docker", "exec", container, "python3", "-c", _PY_SERVER_SCRIPT,
               target_ip, str(port), str(duration)]
    with subprocess.Popen(srv_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as srv:
        try:
            ready = srv.stdout.readline().strip() if srv.stdout else ""
            if ready != "READY":
                rest = srv.stdout.read() if srv.stdout else ""
                return {"ok": False, "tool": "python-tcp", "ul_bytes": 0, "ul_mbps": 0.0,
                        "dl_bytes": 0, "dl_mbps": 0.0,
                        "error": f"python-tcp server failed to start: {(ready + ' ' + rest).strip()[:200]}"}
            return run_python_tcp_client(ue_ip, target_ip, ifname, duration, port)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return {"ok": False, "tool": "python-tcp", "ul_bytes": 0, "ul_mbps": 0.0,
                    "dl_bytes": 0, "dl_mbps": 0.0, "error": str(exc)}
        finally:
            try:
                srv.wait(timeout=3)
            except subprocess.TimeoutExpired:
                srv.kill()


def run_throughput(ue_ip, target_ip, ifname, duration=3.0, container=DEFAULT_CONTAINER,
                   port=DEFAULT_PORT, tool="auto"):
    """Run bi-directional UL + DL throughput test using iperf3 (or Python TCP fallback)."""
    use_iperf = False
    if tool == "iperf3":
        if not shutil.which("iperf3"):
            return {"ok": False, "tool": "iperf3", "ul_bytes": 0, "ul_mbps": 0.0,
                    "dl_bytes": 0, "dl_mbps": 0.0,
                    "error": "iperf3 not installed on host (install iperf3 or use --payload-tool auto)"}
        use_iperf = True
    elif tool == "auto":
        use_iperf = bool(shutil.which("iperf3")) and _container_has(container, "iperf3")
    elif tool != "python":
        raise ValueError(f"unsupported payload tool: {tool}")

    if use_iperf:
        return _run_iperf3(ue_ip, target_ip, ifname, duration, container, port)
    return _run_python_tcp(ue_ip, target_ip, ifname, duration, container, port)


def exercise(ue_ip, ifname, duration=3.0, container=DEFAULT_CONTAINER,
             port=DEFAULT_PORT, tool="auto"):
    """Run ping + bi-directional UL/DL throughput over the UE tunnel."""
    target = peer_ip(ue_ip)
    ping_res = run_ping(ifname, target)
    tp_res = run_throughput(ue_ip, target, ifname, duration=duration,
                            container=container, port=port, tool=tool)
    return {
        "ifname": ifname,
        "ue_ip": ue_ip,
        "peer_ip": target,
        "ping": ping_res,
        "throughput": tp_res,
        "ok": bool(ping_res.get("ok") and tp_res.get("ok")),
    }


def _last_harq_rounds(pattern, text):
    matches = list(pattern.finditer(text))
    if not matches:
        return []
    return [int(val) for val in matches[-1].group(1).split("/")]


def _count_ul_crc_ko(gnb_text):
    """Count UL PUSCH crc=KO failures, exempting Configured Grant DTX during RRC transition.

    For Configured Grant (CS-RNTI, ss_id=0 k2=0), gNB schedules periodic UL occasions
    asynchronously with RRCReconfiguration (Type 1) and RRCRelease/UE Delete (Type 1 & 2).
    Pure DTX (non-finite SINR) on a CG RNTI strictly before the first decoded CG PUSCH
    (and before rrcReconfigurationComplete) or after RRCRelease/UE Delete is normal 3GPP
    transition behavior, provided CG PUSCHs actually decoded during the active session.
    Dynamic PUSCH crc=KO and any active-window or finite-SINR CG crc=KO are always counted.
    """
    cg_rntis = set(_CG_SCHED_RNTI_RE.findall(gnb_text))
    if not cg_rntis:
        return len(_PUSCH_KO_RE.findall(gnb_text))

    lines = gnb_text.splitlines()
    first_cg_ok = {}
    reconf_complete_idx = -1
    release_idx = None
    for idx, line in enumerate(lines):
        if _RRC_RECONF_COMPLETE_RE.search(line):
            reconf_complete_idx = idx
        if release_idx is None and _RRC_RELEASE_RE.search(line):
            release_idx = idx
        m = _PUSCH_LINE_RE.search(line)
        if m and m.group(1) in cg_rntis and m.group(2) == "OK" and m.group(1) not in first_cg_ok:
            first_cg_ok[m.group(1)] = idx

    ko = 0
    for idx, line in enumerate(lines):
        if not _PUSCH_KO_RE.search(line):
            continue
        m = _PUSCH_LINE_RE.search(line)
        if m:
            rnti, _, sinr = m.group(1), m.group(2), m.group(3).lower()
            if rnti in first_cg_ok and sinr in _DTX_SINRS:
                before_active = idx < first_cg_ok[rnti] and (reconf_complete_idx < 0 or idx < reconf_complete_idx)
                after_release = release_idx is not None and idx > release_idx
                if before_active or after_release:
                    continue
        ko += 1
    return ko


def harq_stats(gnb_text, ue_text):
    """Count UL/DL HARQ failures and retransmissions across gNB/DU and UE logs."""
    ul_crc_ko = _count_ul_crc_ko(gnb_text)
    discards = len(_HARQ_DISCARD_RE.findall(gnb_text))
    dl_nacks = len(_PHY_NACK_RE.findall(gnb_text))
    ue_dl_rounds = _last_harq_rounds(_UE_DL_HARQ_RE, ue_text)
    ue_ul_rounds = _last_harq_rounds(_UE_UL_HARQ_RE, ue_text)
    ue_dl_retx = sum(ue_dl_rounds[1:])
    ue_ul_retx = sum(ue_ul_rounds[1:])
    failures = ul_crc_ko + discards + dl_nacks + ue_dl_retx + ue_ul_retx
    return {
        "ok": failures == 0,
        "failures": failures,
        "ul_crc_ko": ul_crc_ko,
        "harq_discards": discards,
        "dl_nacks": dl_nacks,
        "ue_dl_rounds": ue_dl_rounds,
        "ue_ul_rounds": ue_ul_rounds,
        "ue_dl_retx": ue_dl_retx,
        "ue_ul_retx": ue_ul_retx,
    }


def format_harq_failures(stats):
    """Describe non-zero HARQ failure counters concisely."""
    parts = []
    if stats.get("ul_crc_ko"):
        parts.append(f"PUSCH crc=KO={stats['ul_crc_ko']}")
    if stats.get("harq_discards"):
        parts.append(f"discards={stats['harq_discards']}")
    if stats.get("dl_nacks"):
        parts.append(f"DL NACK={stats['dl_nacks']}")
    if stats.get("ue_dl_retx"):
        parts.append(f"UE DL retx={stats['ue_dl_retx']}")
    if stats.get("ue_ul_retx"):
        parts.append(f"UE UL retx={stats['ue_ul_retx']}")
    return ", ".join(parts)


def format_summary(res):
    """Format a compact one-line summary of ping + UL/DL throughput for reports."""
    if not res:
        return ""
    parts = []
    ping = res.get("ping") or {}
    if ping.get("ok"):
        rtt = ping.get("rtt_ms") or {}
        avg = f" {rtt['avg']:.1f}ms" if "avg" in rtt else ""
        parts.append(f"ping {ping['received']}/{ping['transmitted']}{avg}")
    elif ping:
        parts.append(f"ping FAIL ({ping.get('received', 0)}/{ping.get('transmitted', 0)})")
    tp = res.get("throughput") or {}
    if tp.get("ok"):
        parts.append(f"{tp['tool']} UL {tp['ul_mbps']:.2f} / DL {tp['dl_mbps']:.2f} Mbps")
    elif tp:
        err = f" ({tp['error']})" if tp.get("error") else ""
        parts.append(f"{tp.get('tool', 'payload')} FAIL{err}")
    return ", ".join(parts)
