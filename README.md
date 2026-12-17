# OCUDU OAI Connector & 3GPP NR PHY Conformance Suites

> Single-host ZeroMQ bridge between **OCUDU gNB** and **OAI nrUE**, paired with an **8-channel 3GPP NR PHY conformance test harness** (306 runnable cases + 104 OCUDU-unsupported feature records).

*This work was completed with the assistance of Gemini and GPT.*

## Overview

This repository combines two tightly coupled capabilities on a single Linux host without physical RF hardware:

1. **OCUDU–OAI Connector** — Connects pinned, read-only upstream snapshots of **OCUDU gNB** and **OAI nrUE** over local ZeroMQ/TCP IQ sockets (`build/` receives disposable copies with isolated patches from [src/patch/](src/patch/README.md)). It automates:
   - **Baseline n78 attach**: band n78 (20 MHz, 30 kHz SCS, 1T1R) from cell search to `RRC_CONNECTED` with 0 HARQ failures.
   - **5GC end-to-end**: attachment to a local all-in-one Open5GS core for NG setup, NAS registration, PDU session establishment, `oaitun_ue1` bring-up, and bi-directional GTP-U user-plane traffic (`ping` + UL/DL `iperf3`/TCP).
   - **Configuration matrix**: automated execution of every whole-cell configuration shipped in OCUDU (bands n3/n28 FDD and n78 TDD, 10/20/100 MHz, 1T1R/2T2R/4T4R/4T2R, and a CU/DU F1 split) with zero manual edits to upstream configs.
2. **3GPP NR PHY Conformance Suites** — Uses OCUDU gNB (`0ad4b6c`) as a 3GPP reference gNB to systematically test OAI nrUE across all eight NR physical channels (**SSB, PDCCH, PDSCH, PUSCH, PUCCH, PRACH, CSI-RS, SRS**):
   - **306 runnable test cases** gated by radio-level evidence checks ([src/phy_checks.py](src/phy_checks.py)), 5GC user-plane payload verification, and strict 0-HARQ-failure criteria.
   - **104 OCUDU-unsupported 3GPP feature records** mapped to exact 3GPP TS 38.211–38.214 / 38.331 clauses and OCUDU `file:line` constraints.
   - **21 isolated upstream patches** ([src/patch/README.md](src/patch/README.md)) capturing real interoperability and conformance fixes discovered across OAI (14 patches) and OCUDU (6 bug fixes + 1 PHY-observability patch).

```text
   Connector & 3GPP Conformance Harness (link.py / matrix.py / *_suite.py / phy_checks.py)
               │                                │                                │
               ▼                                ▼                                ▼
     OAI nrUE (ZMQ dev)  <── DL/UL IQ (TCP) ──>  OCUDU gNB (ZMQ radio)  <── N2/N3 ──>  Open5GS 5GC
        (oaitun_ue1)                                                                    (ogstun)
```

---

## Preparation & Quick Start

### Pinned Upstream Snapshots

Both upstream trees stay untouched on disk and are locked by content digest in [versions.yaml](versions.yaml):

| Snapshot | Repository | Branch | Commit | Committed | Tree digest |
|---|---|---|---|---|---|
| `repo_ocudu/ocudu-main/` | [`ocudu/ocudu`](https://github.com/ocudu/ocudu) | `main` | `0ad4b6c0ac13e4b22961679d1aa7519a8b41882e` | 2026-12-10 18:32:17 +0100 | `66693df4…` |
| `repo_oai/openairinterface5g-develop/` | [`OPENAIRINTERFACE/openairinterface5g`](https://github.com/OPENAIRINTERFACE/openairinterface5g) | `develop` | `35b6462438ef5856e5fd6b54c90c81885b1aa4f9` | 2026-12-08 14:08:52 +0100 | `c2a96abf…` |

The commits provide provenance and the tree digests provide the lock: exporting either commit and hashing its tree reproduces the digest in [versions.yaml](versions.yaml), so any archive of that commit is accepted while a newer commit on the same branch is rejected. Extract both snapshots into the paths above preserving symlinks. Every build verifies the digests, stages disposable copies under `build/`, and applies patches from [src/patch/](src/patch/README.md) only to those copies. See [docs/SOURCES.md](docs/SOURCES.md).

### Prerequisites

Linux, Bash, GNU Make, Git, `flock`, `patch`, CMake, Ninja, a C/C++ toolchain, Python 3.10+, Docker (for `--core` / 5GC modes), and the native build dependencies of both stacks (ZeroMQ, mbedTLS, libconfig, and an `asn1c` version accepted by OAI). This machine uses `/opt/asn1c/bin/asn1c`; set `MBEDTLS_DIR` for a non-system mbedTLS. Install Python dependencies with:

```bash
python3 -m pip install -r requirements.txt
```

### Build & Smoke Test

```bash
make check                 # verify both snapshot digests and dry-run all 21 patches
make unit                  # run offline unit tests (no build required)
make build JOBS=14         # stage, patch, and build gNB, ocu/odu, and nrUE
make run DURATION=10       # run one isolated n78 link and print PASS/INCOMPLETE
```

`make run` allocates two free loopback ports, starts the OCUDU gNB, waits for cell activation, starts the OAI nrUE with mirrored ports, runs for `DURATION` seconds, stops both processes cleanly, and checks the logs:

```text
ok   RRC setup (gNB)
ok   RRC connected (UE)
ok   0 HARQ failures
PASS
```

To enable `--core` mode for `make test-core`, `make matrix-core`, and the `make <channel>-core` conformance suites, grant tunnel capabilities to `nr-uesoftmodem` after every `make build` that relinks it, and start Open5GS:

```bash
sudo setcap cap_net_admin,cap_net_raw+ep build/oai/nr-uesoftmodem
make core-up               # builds Open5GS container on first use, starts it, and waits
```

`make clean` removes `build/`. To check ZMQ sample plumbing without OAI, run `src/scripts/ue_zmq_stub.py`, which binds the UL socket, answers the gNB's sample requests, and can dump or inject IQ samples.

---

## Part 1: OCUDU–OAI Connector

### 5GC End-to-End (`test-core`)

The `core` profile reuses the baseline n78 cell configuration and layers [src/configs/gnb_zmq_with_core.yml](src/configs/gnb_zmq_with_core.yml) on top to route N2/N3 through the all-in-one Open5GS container shipped in the OCUDU snapshot. Its default subscriber, DNN, and slice already match [src/configs/ue_zmq.conf](src/configs/ue_zmq.conf), so no manual provisioning is required.

```bash
make core-up                        # or: bash src/scripts/5gc.sh up
make test-core DURATION=20          # gNB + UE + Open5GS, checked end to end
bash src/scripts/5gc.sh status      # inspect container, ogstun, and AMF socket
make core-down                      # or: bash src/scripts/5gc.sh down [--purge]
```

`make test-core` (and all `--core` matrix/conformance runs) passes when the gNB completes NG setup and PDU session resource setup, the UE logs registration accept, PDU session accept, and `oaitun_ue1`, bi-directional user-plane traffic succeeds (ICMP `ping` plus UL/DL `iperf3`, or the built-in Python TCP transfer against `ogstun`), and zero HARQ failures occur across both stacks:

```text
ok   RRC setup (gNB)
ok   RRC connected (UE)
ok   0 HARQ failures
ok   NG setup (gNB/AMF)
ok   registration accept (UE)
ok   PDU session accept (UE)
ok   PDU session setup (gNB)
ok   UE tunnel
ok   ping (bi-dir ICMP)
ok   UL payload
ok   DL payload
PASS
```

| Element | Value |
|---|---|
| Docker network | `open5gsnet 10.53.1.0/24`, host address `10.53.1.1` |
| AMF / UPF | `10.53.1.2`, SCTP 38412 and UDP 2152 |
| gNB binding | `cu_cp.amf.bind_addrs` and `cu_up.ngu.socket.bind_addr` = `10.53.1.1` |
| Subscriber | IMSI `001010123456780`, DNN `internet`, SST 1, UE IPv4 `10.45.1.2` |
| UE tunnel | `oaitun_ue1` (requires `cap_net_admin,cap_net_raw+ep`) |

See [docs/VALIDATION.md](docs/VALIDATION.md) for the recorded baseline and 5GC validation evidence.

> **Host notes for 5GC mode:**
> - `make test-core` fails with `AMF not reachable` if Open5GS is not running.
> - Because `oaitun_ue1` owns only `10.45.1.2/32`, `ping -I oaitun_ue1 10.45.0.1` works out of the box, while route-based tools need `sudo ip route add 10.45.0.0/24 dev oaitun_ue1` (both ends share the host, so do not route toward the container).
> - Docker copies proxy settings from `~/.docker/config.json` into containers, which breaks `127.0.0.0/8` SBI traffic between Open5GS NFs; `src/scripts/5gc.sh` clears them automatically. Build containers use `--network=host` so a local `127.0.0.1` proxy remains reachable; if the base image cannot be pulled directly, pre-tag a mirrored image as `ubuntu:22.04`.

### Configuration Matrix

The baseline n78 cell is one point in the OCUDU configuration library. The configuration matrix runs every upstream file that describes a complete cell and can start in this harness — **n3 FDD, n28 FDD, n78 at 10/20/100 MHz, 1T1R/2T2R/4T4R/4T2R** — plus the **CU/DU F1 split**. Non-runnable configs (such as the XnAP multi-gNB example and the Picocom Open Fronthaul cell) are recorded in a skip ledger with explicit reasons.

Upstream files are never modified: `src/derive.py` strips RF/OFH radio blocks, injects ZMQ ports into `results/matrix/<case>/gnb.yml`, and derives the exact UE command line (including the FDD UL/DL carrier offset `--CO`) from the cell parameters announced by the gNB at startup.

```bash
make matrix DURATION=12                            # all runnable cases + skip ledger (RRC only)
make matrix-core CASES=n3_20mhz_fdd_n310           # with Open5GS + ping & UL/DL iperf3/TCP
make matrix KIND=cell                              # whole-cell configurations only
make matrix CASES=n3_20mhz_fdd_n310 DURATION=20    # single case
python3 src/matrix.py --list                       # full inventory with skip reasons
```

Verdicts are `PASS`, `INCOMPLETE` (both sides ran, but stopped before the target milestone or recorded HARQ failures), `FAIL` (a process refused to start or crashed), or `SKIP`. Zero-HARQ gating checks 0 PUSCH `crc=KO`, 0 HARQ discards, 0 DL NACKs, and 0 UE DL/UL HARQ retransmissions. `make matrix` exits non-zero on any `FAIL` or `INCOMPLETE`. Every case saves `gnb.yml`, `gnb.log`, `ue.log`, and `verdict.json`, and each run generates `results/matrix/matrix.md`.

**Measured matrix status:** **8 PASS** (all n78 10/20/100 MHz 1T1R/2T2R/4T4R cells, n28 10 MHz 2T2R FDD, n3 20 MHz 1T1R FDD including `ss2_type: common`, and `cu_du_split`), **1 FAIL** (`n78_100mhz_4x2_ofh`, asymmetric 4T2R where OAI ships no 4R2T UE capability file), and **29 SKIP**. See [docs/CONFIG_MATRIX.md](docs/CONFIG_MATRIX.md) for the full table and root-cause analysis.

---

## Part 2: 3GPP NR PHY Conformance Suites

Standard `gnb*.yml` configs exercise only a narrow slice of 3GPP NR physical-layer options. Eight dedicated per-channel suites (`src/<channel>_suite.py`) drive the connector across every PHY configuration knob supported by the pinned OCUDU gNB (`0ad4b6c`), verifying OAI nrUE behavior against OCUDU as a 3GPP reference gNB and cataloging every 3GPP feature OCUDU itself cannot run (with exact 3GPP spec references and OCUDU `file:line` constraints).

### Running the Suites

```bash
# Inspect runnable cases and the OCUDU-unsupported ledger for any channel
make ssb-list      # also: pdcch-list, pdsch-list, pusch-list, pucch-list, prach-list, csirs-list, srs-list

# Run a full channel suite in --core mode (5GC + ping + UL/DL payload + 0 HARQ failures + PHY checks)
make pucch-core DURATION=20 PAYLOAD_DURATION=2

# Run without 5GC (RRC + PHY checks only; use *-core for cases requiring post-registration traffic)
make ssb DURATION=15

# Filter by dimension or individual case names
make pusch-core DIMENSION=transform_precoding
make prach-core CASES=prach_fdd_fmt0_idx16,prach_tdd_fmtC0_idx172
```

### Radio-Evidence Verdict Checks

Every suite records channel-specific observations under `checks` in `verdict.json` via [src/phy_checks.py](src/phy_checks.py) (backed by [OCUDU patch 0007](src/patch/README.md), which logs negotiated codebooks, scheduled grant parameters, and completed PUCCH repetition bursts). Missing or inconsistent radio evidence downgrades an otherwise connected link to `INCOMPLETE`.

Checked evidence includes PBCH/SIB1 decoding, random-access message sequences, DCI formats and aggregation levels, shared-channel grants matched to PHY transmissions, Configured Grants (Type 1 & Type 2), decoded PUCCH formats/hopping/repetitions, CSI-RS detection and codebook negotiation, and SRS correlation SNR/EPRE-RSRP validity.

### Conformance Summary Across All 8 Channels

> **Verification caveat:** The CSI-RS row reflects the refreshed run with the strict radio-evidence checks in [src/phy_checks.py](src/phy_checks.py) and [OCUDU patch 0007](src/patch/README.md). The other seven rows preserve earlier `--core` suite results, where a `PASS` confirmed end-to-end attachment, user-plane payload, and 0 HARQ failures but did not yet enforce every per-case radio-evidence assertion. Rebuild with `make build` before re-running suites under the new checks.

| Channel | Docs | Runnable | PASS | INCOMPLETE | FAIL | OCUDU-Unsupported | Key Fixes & Findings |
|---|---|---:|---:|---:|---:|---:|---|
| **SSB** | [spec](docs/SSB_CONFORMANCE.md) · [results](docs/SSB_RESULTS.md) | 31 | **31** | 0 | 0 | 13 | 100% PASS (`oai/0003`–`0008`, `ocudu/0001`–`0003`: Case C `L_max` threshold, long PRACH race, FR2 stack overflow, PDCCH LLR stride, short PRACH CP, `N_TA_offset`, DMRS pos3, 8-beam CORESET#0, FR2 B4 threshold) |
| **PDCCH** | [spec](docs/PDCCH_CONFORMANCE.md) · [results](docs/PDCCH_RESULTS.md) | 31 | **31** | 0 | 0 | 14 | 100% PASS (`oai/0006`, `ocudu/0001`: mixed CORESET durations and SS0 non-zero symbol DMRS pos3) |
| **PDSCH** | [spec](docs/PDSCH_CONFORMANCE.md) · [results](docs/PDSCH_RESULTS.md) | 39 | **39** | 0 | 0 | 13 | 100% PASS with 0 HARQ failures |
| **PUSCH** | [spec](docs/PUSCH_CONFORMANCE.md) · [results](docs/PUSCH_RESULTS.md) | 40 | **40** | 0 | 0 | 13 | 100% PASS (`oai/0009`–`0010`, `ocudu/0004`: transform-precoding DMRS/Msg3, Configured Grant Type 1 & Type 2, narrow RB MCS step-down, UE `rx2tx` capability for `min_k2=2`) |
| **PUCCH** | [spec](docs/PUCCH_CONFORMANCE.md) · [results](docs/PUCCH_RESULTS.md) | 45 | 29 | 9 | 7 | 11 | **29 / 29 Format 0/1/2 PASS** (`oai/0013`–`0014`, `derive.py`: Format 2 intra-slot hopping, `rx2tx=1` ZMQ/rfsim TX align & reorder flush, `min_k1`/`min_k2` derivation); remaining 16 are Format 3/4 (unimplemented/broken in upstream OAI) |
| **PRACH** | [spec](docs/PRACH_CONFORMANCE.md) · [results](docs/PRACH_RESULTS.md) | 47 | **47** | 0 | 0 | 14 | 100% PASS (`oai/0004`, `oai/0007`, `oai/0012`, `ocudu/0005`: Rel-16 2-step RACH shared ROs/MsgA scrambling/MsgB `successRAR`, Format 2/3 `ZCZ=0` thresholds, short CP & long PRACH race) |
| **CSI-RS** | [spec](docs/CSIRS_CONFORMANCE.md) · [results](docs/CSIRS_RESULTS.md) | 37 | **36** | 1 | 0 | 14 | **36 / 37 PASS** (`oai/0011`, `ocudu/0006`–`0007`: TBS fractional `N_info` truncation, PDSCH-to-CSI-RS power offset sign, CSI-Part1 invalid-payload accounting); `csirs_4port_type2_codebook` is `INCOMPLETE` because OAI UE falls back from Type-II to Type-I |
| **SRS** | [spec](docs/SRS_CONFORMANCE.md) · [results](docs/SRS_RESULTS.md) | 36 | **36** | 0 | 0 | 12 | 100% PASS with gNB PHY SRS correlation checks (`+45.6..+55.9 dB` median SNR, `|EPRE-RSRP| <= 0.5 dB`, valid ratio `>= 80%`) and 0 HARQ failures |
| **Total** | `docs/*_verdicts.json` | **306** | **289** | **10** | **7** | **104** | Machine-readable verdicts & unsupported ledgers in `docs/*_verdicts.json` |

### Upstream Fixes Discovered

Running the connector matrix and 3GPP conformance suites surfaced **20 upstream bugs** across both stacks plus **1 observability addition**, all maintained as reviewable `-p1` patches in [src/patch/](src/patch/README.md):

- **OAI nrUE (`src/patch/oai/0001`–`0014`)**: common search-space monitoring alongside dedicated CSS, same-size UL/DL DCI decoding in one slot, Case C `L_max` frequency threshold, long PRACH race condition, FR2 PRACH stack overflow, mixed-duration CORESET LLR stride, short PRACH CP boundary extension, default `N_TA_offset` before SIB1, transform-precoding DMRS/Msg3, Configured Grant Type 1 & Type 2, TBS `N_info` fractional truncation, Rel-16 2-step RACH shared ROs, PUCCH Format 2 intra-slot frequency hopping, and `rx2tx=1` rfsim/ZMQ TX alignment & reorder flush.
- **OCUDU gNB (`src/patch/ocudu/0001`–`0007`)**: DMRS Type A `pos3` when `min_pdsch_symbol >= 3`, CORESET#0 widening for multi-beam SSB/SIB1, FR2 B4 and Format 2/3 `ZCZ=0` PRACH thresholds, UL MCS step-down under narrow RB caps, FAPI PDSCH power-control offset sign, and negotiated PHY setting logging (`0007`).

---

## Repository Layout

```text
repo_ocudu/ocudu-main/                    # pinned OCUDU snapshot, read-only (not tracked)
repo_oai/openairinterface5g-develop/      # pinned OAI snapshot, read-only (not tracked)
versions.yaml                             # SHA-256 tree digests & commit provenance
src/
  configs/gnb_zmq_n78_20mhz.yml           # baseline cell: n78, 20 MHz, 30 kHz, PCI 1, 1T1R, no_core
  configs/gnb_zmq_with_core.yml           # 5GC overlay: AMF, NG-U, and core-compatible timers
  configs/ue_zmq.conf                     # nrUE config incl. soft SIM subscriber
  patch/                                  # 21 upstream patches (14 OAI, 7 OCUDU; see src/patch/README.md)
  scripts/prepare.py                      # verify snapshot digests, stage & patch build copies
  scripts/build.sh                        # build OCUDU gNB/ocu/odu and OAI nrUE with ZMQ radio
  scripts/5gc.sh                          # build, start, inspect, and remove Open5GS container
  scripts/run_gnb.sh, run_ue.sh           # start one side manually
  scripts/ue_zmq_stub.py                  # fake UE peer: validates ZMQ sockets without OAI
  scripts/verify.sh                       # refuse test targets before a completed build
  link.py                                 # run one isolated link, verify, and tear down
  payload.py                              # 5GC user-plane checks (ping + iperf3/TCP UL & DL)
  cases.py                                # matrix: upstream YAML to case/skip classification
  derive.py                               # derive ZMQ gNB YAML and OAI nrUE CLI args from cell params
  matrix.py                               # configuration matrix runner, judge, and report generator
  ssb_suite.py, pdcch_suite.py,           # 3GPP NR PHY conformance suites (8 channels;
  pdsch_suite.py, pusch_suite.py,         #   each supports --list, --core, --dimension, --cases)
  pucch_suite.py, prach_suite.py,
  csirs_suite.py, srs_suite.py
  phy_checks.py                           # per-channel radio-evidence assertions
  tests/                                  # offline unit tests (`make unit`)
docs/                                     # SOURCES.md, VALIDATION.md, CONFIG_MATRIX.md,
                                          #   per-channel *_CONFORMANCE.md, *_RESULTS.md, *_verdicts.json
build/                                    # generated build copies & binaries (ignored by git)
```

---

## Limits & Scope

- **Single UE & baseline scope**: `make run`, `make test-core`, and `run_ue.sh` target one fixed baseline (n78, 20 MHz, 30 kHz, 1T1R). Other bands, bandwidths, MIMO layers (up to 4T4R), and the CU/DU split are exercised by `make matrix` / `make matrix-core`, and per-channel PHY parameters by the conformance suites — all single-UE.
- **Separate no-core and core profiles**: the base config keeps `no_core: true` and 1 s timers to cycle RRC quickly; the 5GC overlay raises those timers, so the two profiles remain separate.
- **Protocol & baseband focus (no RF impairment)**: both radio stacks and Open5GS run on one host over lossless ZeroMQ IQ links. This validates baseband/protocol interoperability rather than RF behavior, fading channels, or a physically separate packet core. Consequently, some configuration details (such as a HARQ RV sequence on a link with zero retransmissions) remain unverified.
- **Known stack gaps**: 104 3GPP PHY features are unsupported by the pinned OCUDU snapshot (documented per channel in `docs/*_CONFORMANCE.md`); upstream OAI nrUE currently lacks working PUCCH Format 3/4 support (16 cases), Type-II CSI codebook negotiation (`csirs_4port_type2_codebook`), and asymmetric 4R2T UE capability profiles (`n78_100mhz_4x2_ofh`).

---

## Sources & Licenses

Both upstream snapshots keep their own license notices; the license texts this repository ships are in [LICENSES/](LICENSES/). Upstream repositories, build artifacts, and captured traffic are not distributed here.
