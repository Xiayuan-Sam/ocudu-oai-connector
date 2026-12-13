#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Fake OAI-UE-side ZeroMQ peer for an OCUDU gNB.

Step 1 of the bring-up: proves the socket wiring, the port crossing and the
sample format before OAI is involved at all.

Wire protocol (identical on both sides, see ocudu/lib/radio/zmq and
oai/radio/zmq):
  * DL: the gNB binds ZMQ_REP; the peer sends a 1-byte request and receives
        N complex-float samples (float32 I, float32 Q, interleaved).
  * UL: the peer binds ZMQ_REP; the gNB connects ZMQ_REQ, sends a 1-byte
        request and receives N complex-float samples.

Usage:
  ./ue_zmq_stub.py                                # zeros in UL, stats from DL
  ./ue_zmq_stub.py --ul-noise-amp 0.001           # noise in UL
  ./ue_zmq_stub.py --dl-dump /tmp/dl.cf32         # dump the DL stream
"""

import argparse
import array
import random
import signal
import sys
import threading
import time

import zmq

CF_T_BYTES = 8  # complex float


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.dl_blocks = 0
        self.dl_samples = 0
        self.dl_peak = 0.0
        self.dl_block_sizes = {}
        self.ul_blocks = 0
        self.ul_samples = 0
        self.t0 = time.monotonic()

    def on_dl(self, nsamples, peak):
        with self.lock:
            self.dl_blocks += 1
            self.dl_samples += nsamples
            self.dl_peak = max(self.dl_peak, peak)
            self.dl_block_sizes[nsamples] = self.dl_block_sizes.get(nsamples, 0) + 1

    def on_ul(self, nsamples):
        with self.lock:
            self.ul_blocks += 1
            self.ul_samples += nsamples

    def snapshot(self):
        with self.lock:
            elapsed = time.monotonic() - self.t0
            return (
                self.dl_blocks,
                self.dl_samples,
                self.dl_peak,
                dict(self.dl_block_sizes),
                self.ul_blocks,
                self.ul_samples,
                elapsed,
            )


def dl_thread(ctx, addr, stats, stop, dump_path):
    sock = ctx.socket(zmq.REQ)
    sock.setsockopt(zmq.LINGER, 0)
    sock.setsockopt(zmq.SNDTIMEO, 500)
    sock.connect(addr)
    dump = open(dump_path, "wb") if dump_path else None
    print(f"[stub] DL: connected to gNB TX (REP) at {addr}", flush=True)
    try:
        while not stop.is_set():
            try:
                sock.send(b"\x00")
            except zmq.Again:
                continue
            except zmq.ZMQError:
                break
            # REQ must finish this receive before sending the next request.
            while not stop.is_set() and not sock.poll(500, zmq.POLLIN):
                pass
            if stop.is_set():
                break
            try:
                buf = sock.recv()
            except zmq.ZMQError:
                break
            n = len(buf) // CF_T_BYTES
            if n == 0:
                continue
            samples = array.array("f")
            samples.frombytes(buf[: n * CF_T_BYTES])
            peak = max(max(samples), -min(samples))
            stats.on_dl(n, peak)
            if dump is not None:
                dump.write(buf[: n * CF_T_BYTES])
    finally:
        if dump is not None:
            dump.close()
        sock.close()


def ul_thread(ctx, addr, stats, stop, block, noise_amp):
    sock = ctx.socket(zmq.REP)
    sock.setsockopt(zmq.LINGER, 0)
    sock.setsockopt(zmq.RCVTIMEO, 500)
    sock.setsockopt(zmq.SNDTIMEO, 500)
    sock.bind(addr)
    print(f"[stub] UL: bound gNB RX (REQ) peer at {addr}", flush=True)

    payload_bytes = CF_T_BYTES * block
    if noise_amp > 0.0:
        # Pre-generate a larger pool and slice at random sample offsets so UL noise
        # is fast without repeating the exact same vector every slot.
        pool_samples = max(block * 8, 65536)
        pool = memoryview(
            array.array("f", (random.gauss(0.0, noise_amp) for _ in range(2 * pool_samples))).tobytes()
        )
        max_offset = pool_samples - block
    else:
        pool = None
        zeros = bytes(payload_bytes)
    try:
        while not stop.is_set():
            try:
                sock.recv()
            except zmq.Again:
                continue
            except zmq.ZMQError:
                break
            if pool is not None:
                start = random.randint(0, max_offset) * CF_T_BYTES
                payload = pool[start:start + payload_bytes]
            else:
                payload = zeros
            try:
                sock.send(payload)
            except zmq.Again:
                continue
            except zmq.ZMQError:
                break
            stats.on_ul(block)
    finally:
        sock.close()


def report_loop(stats, stop, srate):
    last = (0, 0, 0.0, {}, 0, 0, 0.0)
    while not stop.wait(1.0):
        cur = stats.snapshot()
        d_blocks = cur[0] - last[0]
        d_dl = cur[1] - last[1]
        d_ul = cur[5] - last[5]
        print(
            f"[stub] DL {d_blocks:5d} blk/s {d_dl:8d} smp/s "
            f"({d_dl / max(srate, 1.0) * 100.0:6.2f}% of real time) "
            f"peak={cur[2]:.3f} | UL {d_ul:8d} smp/s | sizes={cur[3]}",
            flush=True,
        )
        last = cur


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dl", default="tcp://127.0.0.1:2000", help="gNB TX endpoint (REP bind on gNB side)")
    ap.add_argument("--ul", default="tcp://127.0.0.1:2001", help="gNB RX endpoint (REQ connect on gNB side)")
    ap.add_argument("--ul-block", type=int, default=11520, help="samples per UL reply (default: 1 slot @ 23.04 Msps)")
    ap.add_argument("--ul-noise-amp", type=float, default=0.0, help="std-dev of the UL noise (0 = zeros)")
    ap.add_argument("--srate", type=float, default=23.04e6, help="sampling rate, only used for the stats")
    ap.add_argument("--dl-dump", default=None, help="write the received DL samples to this file (cf32)")
    args = ap.parse_args()

    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    ctx = zmq.Context()
    stats = Stats()

    threads = [
        threading.Thread(target=dl_thread, args=(ctx, args.dl, stats, stop, args.dl_dump), daemon=True),
        threading.Thread(target=ul_thread, args=(ctx, args.ul, stats, stop, args.ul_block, args.ul_noise_amp), daemon=True),
        threading.Thread(target=report_loop, args=(stats, stop, args.srate), daemon=True),
    ]
    for t in threads:
        t.start()

    failed = False
    print("[stub] running, Ctrl-C to stop", flush=True)
    try:
        while not stop.wait(0.2):
            if not all(t.is_alive() for t in threads):
                stop.set()
                failed = True
    except KeyboardInterrupt:
        stop.set()
    for t in threads:
        t.join(timeout=1.0)
    ctx.destroy(linger=0)
    d = stats.snapshot()
    print(f"[stub] total: DL {d[1]} samples / {d[0]} blocks, UL {d[5]} samples", flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
