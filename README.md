# OCUDU OAI Connector

This work was completed with the assistance of Gemini.

The OCUDU gNB and the OAI nrUE exchange complex IQ samples over local ZeroMQ/TCP instead of radios, so one host can drive both stacks. Four milestones are covered here: the UE finds the OCUDU cell in band n78 and reaches `RRC_CONNECTED`, the same link attaches to a local Open5GS to exercise NAS registration, PDU session setup and the GTP-U user plane, a configuration matrix runs every whole-cell configuration the OCUDU snapshot ships (other bands, bandwidths, 2T2R/4T4R and a CU/DU split), and eight 3GPP PHY conformance suites (SSB, PDCCH, PDSCH, PUSCH, PUCCH, PRACH, CSI-RS, SRS) use OCUDU as a 3GPP reference standard to systematically verify OAI nrUE across 306 runnable test cases and record 104 OCUDU-unsupported 3GPP features.

```
OAI nrUE (ZMQ device)  <-- DL/UL IQ over TCP loopback -->  OCUDU gNB (ZMQ radio)
```

Both upstream snapshots stay untouched on disk: the connector keeps any required fixes as patches under [src/patch/](src/patch/README.md) applied only to the disposable build copies, alongside the build options, configuration files, and scripts that start, stop and check the link.

## Layout

```text
repo_ocudu/ocudu-main/                    # pinned snapshot, not tracked
repo_oai/openairinterface5g-develop/      # pinned snapshot, not tracked
src/
  configs/gnb_zmq_n78_20mhz.yml           # cell: n78, 20 MHz, 30 kHz, PCI 1, 1T1R, no_core
  configs/gnb_zmq_with_core.yml           # overlay: AMF, NG-U and the timers a core needs
  configs/ue_zmq.conf                     # nrUE config incl. the soft SIM subscriber
  patch/                                  # 21 upstream patches (14 OAI, 7 OCUDU, see patch/README.md)
  scripts/prepare.py                      # verify snapshots, stage & patch build sources
  scripts/build.sh                        # build gNB and nrUE with the ZMQ radio
  scripts/5gc.sh                          # build, start, inspect and remove Open5GS
  scripts/run_gnb.sh, run_ue.sh           # start one side by hand
  scripts/ue_zmq_stub.py                  # fake UE peer: validates the sockets without OAI
  scripts/verify.sh                       # refuse test targets before a finished build
  link.py                                 # run one isolated link, check it, stop it
  payload.py                              # 5GC user-plane payload checks (ping + iperf3/TCP UL & DL)
  cases.py                                # matrix: which upstream configuration is which case
  derive.py                               # matrix: upstream YAML -> ZMQ case, UE arguments
  matrix.py                               # matrix: run the cases, judge, record, report
  ssb_suite.py, pdcch_suite.py,           # 3GPP PHY conformance suites (8 channels:
  pdsch_suite.py, pusch_suite.py,         #   SSB, PDCCH, PDSCH, PUSCH, PUCCH, PRACH,
  pucch_suite.py, prach_suite.py,         #   CSI-RS, SRS; each with --list / --core)
  csirs_suite.py, srs_suite.py
  phy_checks.py                           # per-channel radio evidence checks
  tests/                                  # offline unit tests
docs/                                     # matrix & per-channel conformance specs + live results
build/                                    # generated, ignored by git
```

## Preparation

The two snapshots are pinned to these upstream commits:

| Snapshot | Repository | Branch | Commit | Committed | Tree digest |
|---|---|---|---|---|---|
| `repo_ocudu/ocudu-main/` | [`ocudu/ocudu`](https://github.com/ocudu/ocudu) | `main` | `0ad4b6c0ac13e4b22961679d1aa7519a8b41882e` | 2026-12-10 18:32:17 +0100 | `66693df4…` |
| `repo_oai/openairinterface5g-develop/` | [`OPENAIRINTERFACE/openairinterface5g`](https://github.com/OPENAIRINTERFACE/openairinterface5g) | `develop` | `35b6462438ef5856e5fd6b54c90c81885b1aa4f9` | 2026-12-08 14:08:52 +0100 | `c2a96abf…` |

The commits are provenance, the digests are the lock: exporting either commit and hashing its
tree reproduces the digest in [versions.yaml](versions.yaml), so any archive of that commit is
accepted while a newer commit of the same branch is not. Extract the two snapshots into the
paths above, preserving symlinks. The directories are treated as read-only inputs: their content digest is checked against the lock file on every build, and `build/` gets disposable copies with any patches from [src/patch/](src/patch/README.md) applied. See [docs/SOURCES.md](docs/SOURCES.md).

Required: Linux, Bash, GNU Make, Git, `flock`, `patch`, CMake, Ninja, a C/C++ toolchain, Python 3.10+ and the native build dependencies of both sides (ZeroMQ, mbedTLS, libconfig, and an asn1c that satisfies OAI). This machine uses `/opt/asn1c/bin/asn1c`; set `MBEDTLS_DIR` for a non-system mbedTLS. `python3 -m pip install -r requirements.txt`.

## Quick start

```bash
make check                 # verify both snapshots and dry-run patches
make unit                  # run offline unit tests (no build required)
make build JOBS=14         # stage, patch, and build gNB, ocu/odu, and nrUE
make run DURATION=10       # one link, then a PASS/INCOMPLETE verdict
```

`make run` allocates two free loopback ports, starts the gNB, waits for the cell to activate, starts the UE with the mirrored ports, waits `DURATION` seconds, stops both and checks the logs:

```
ok   RRC setup (gNB)
ok   RRC connected (UE)
ok   0 HARQ failures
PASS
```

`make clean` removes `build/`.

The ZMQ wiring is checked without OAI by `src/scripts/ue_zmq_stub.py`: it binds the UL socket, answers the gNB's sample requests and can dump or inject samples, which is the quickest way to tell a radio problem from a UE problem.

## Configuration matrix

The n78 cell above is one point in the OCUDU configuration library. The matrix runs every
configuration that describes a whole cell and can start in this harness — n3 FDD, n28 FDD,
n78 at 10/20/100 MHz, 1T1R, 2T2R, 4T4R and 4T2R — plus the CU/DU split. Configurations that
cannot run here, including the XnAP example and the picocom front-haul cell, are listed as
skipped with the reason. The upstream files are only loaded:
the radio sections are replaced by the ZMQ radio in `results/matrix/<case>/gnb.yml`, and the
UE command line (including the FDD UL/DL carrier offset `--CO`) is derived from the cell the
gNB announces, so no upstream configuration is edited.

```bash
make matrix DURATION=12                            # all runnable cases plus the skip ledger
make matrix-core CASES=n3_20mhz_fdd_n310           # attach to Open5GS + ping & UL/DL iperf3/TCP
make matrix KIND=cell                              # only the whole-cell configurations
make matrix CASES=n3_20mhz_fdd_n310 DURATION=20    # one case
python3 src/matrix.py --list                       # the inventory, with skip reasons
```

Without `--core`, the verdict is `PASS` (gNB RRC setup, UE `RRC_CONNECTED`, and 0 HARQ failures), `INCOMPLETE` (both sides ran,
the link stopped at a named step or recorded HARQ failures), `FAIL` (a process refused to start or died) or `SKIP` (no
cell, or an overlay this harness cannot exercise). With `--core` (`make matrix-core` or `CORE=1`),
every case attaches to the local Open5GS 5GC and `PASS` also requires NG setup, NAS registration,
PDU session establishment, `oaitun_ue1`, ICMP `ping`, bi-directional UL + DL payload
(`iperf3` when installed on host and container, otherwise a built-in Python TCP transfer), and
0 HARQ failures (0 PUSCH `crc=KO`, 0 HARQ discards, 0 DL NACKs, 0 UE DL/UL HARQ retransmissions).
`make matrix` exits non-zero when a case is `FAIL` or `INCOMPLETE`. Every case keeps `gnb.yml`,
`gnb.log`, `ue.log` and `verdict.json`, and the run writes `results/matrix/matrix.md`.

Current measured status: **8 PASS** (all n78 10/20/100 MHz 1T1R/2T2R/4T4R cells, n28 10 MHz 2T2R FDD, n3 20 MHz 1T1R FDD including `ss2_type: common`, and `cu_du_split`), **1 FAIL** (`n78_100mhz_4x2_ofh`, asymmetric 4T2R where OAI has no 4R2T UE capability file), and **29 SKIP**. See [docs/CONFIG_MATRIX.md](docs/CONFIG_MATRIX.md) for the full table and analysis, and [src/patch/README.md](src/patch/README.md) for the OAI patch list.

## 3GPP PHY Conformance Suites

The default `gnb*.yml` configs only cover a narrow slice of 3GPP NR physical-layer options. Eight per-channel conformance suites use OCUDU gNB (`34c973a`) as the 3GPP reference to exercise OAI nrUE across every supported configuration knob and explicitly record every 3GPP feature OCUDU itself cannot run (with exact 3GPP spec references and OCUDU source `file:line` constraints):

```bash
# List runnable cases and OCUDU-unsupported ledger for any channel
make ssb-list      # also: pdcch-list, pdsch-list, pusch-list, pucch-list, prach-list, csirs-list, srs-list

# Run a full channel suite in --core mode (5GC + ping + UL/DL iperf3 + 0 HARQ failures)
make pucch-core DURATION=20 PAYLOAD_DURATION=2

# Filter by dimension or individual case names
make pusch-core DIMENSION=transform_precoding
make prach-core CASES=prach_fdd_fmt0_idx16,prach_tdd_fmtC0_idx172
```

Run `make build` before using the updated verdict checks. [OCUDU patch 0007](src/patch/README.md) adds the negotiated codebook and grant fields used by the suites. Each case records its observations in `verdict.json` under `checks`. Missing or inconsistent PHY evidence changes an otherwise successful run to `INCOMPLETE`. Use `--core` for cases that need post-registration traffic.

The checks cover PBCH and SIB1, random access messages, DCI formats and aggregation levels, shared-channel grants matched to PHY transmissions, configured grants, decoded PUCCH formats, hopping, repetitions, CSI and SRS. A PASS covers the checks recorded for that case. Some configuration details, such as an RV sequence on a link with no retransmissions, remain unverified.

**Historical core results.** Only the CSI-RS row has been refreshed with the new checks. Other rows preserve the earlier results, which can include successful links without evidence for the requested feature. The totals do not measure coverage under the new criteria.

| Channel | Suite | Runnable | PASS | INCOMPLETE | FAIL | OCUDU-Unsupported | Status & Key Fixes / Findings |
|---|---|---:|---:|---:|---:|---:|---|
| **SSB** | [spec](docs/SSB_CONFORMANCE.md) / [results](docs/SSB_RESULTS.md) | 31 | **31** | 0 | 0 | 13 | 100% PASS (fixed via `oai/0003`–`0008` + `ocudu/0001`–`0003`: Case C threshold, long PRACH race, FR2 stack overflow, PDCCH LLR stride, short PRACH CP, `N_TA_offset`, DMRS pos3, 8-beam CORESET#0, FR2 B4 threshold) |
| **PDCCH** | [spec](docs/PDCCH_CONFORMANCE.md) / [results](docs/PDCCH_RESULTS.md) | 31 | **31** | 0 | 0 | 14 | 100% PASS (fixed via `oai/0006` + `ocudu/0001`: mixed CORESET durations and SS0 non-zero symbol DMRS pos3) |
| **PDSCH** | [spec](docs/PDSCH_CONFORMANCE.md) / [results](docs/PDSCH_RESULTS.md) | 39 | **39** | 0 | 0 | 13 | 100% PASS with 0 HARQ failures |
| **PUSCH** | [spec](docs/PUSCH_CONFORMANCE.md) / [results](docs/PUSCH_RESULTS.md) | 40 | **40** | 0 | 0 | 13 | 100% PASS (fixed via `oai/0009`–`0010` + `ocudu/0004`: transform-precoding DMRS/Msg3, Configured Grant Type 1 & Type 2, narrow RB MCS step-down, UE `rx2tx` capability for `min_k2=2`) |
| **PUCCH** | [spec](docs/PUCCH_CONFORMANCE.md) / [results](docs/PUCCH_RESULTS.md) | 45 | 29 | 9 | 7 | 11 | **29 / 29 Format 0/1/2 PASS** (fixed via `oai/0013`–`0014` + `derive.py`: Format 2 intra-slot hopping, `rx2tx=1` ZMQ/rfsim TX align & reorder flush, `min_k1`/`min_k2` `rx2tx` derivation); remaining 16 are Format 3/4 (unimplemented/broken in upstream OAI) |
| **PRACH** | [spec](docs/PRACH_CONFORMANCE.md) / [results](docs/PRACH_RESULTS.md) | 47 | **47** | 0 | 0 | 14 | 100% PASS (fixed via `oai/0004`, `oai/0007`, `oai/0012` + `ocudu/0005`: Rel-16 2-step RACH shared ROs/MsgA scrambling/MsgB `successRAR`, Format 2/3 `ZCZ=0` thresholds, short CP & long PRACH race) |
| **CSI-RS** | [spec](docs/CSIRS_CONFORMANCE.md) / [results](docs/CSIRS_RESULTS.md) | 37 | **36** | 1 | 0 | 14 | Type-II fell back to Type-I. The CSI-Part1 denominator now includes invalid payloads. |
| **SRS** | [spec](docs/SRS_CONFORMANCE.md) / [results](docs/SRS_RESULTS.md) | 36 | **36** | 0 | 0 | 12 | 100% PASS with gNB PHY SRS correlation checks (`+45.6..+55.9 dB` median SNR, `|EPRE-RSRP| <= 0.5 dB`, valid ratio `>= 80%`) and 0 HARQ failures |
| **Total** | | **306** | **289** | **10** | **7** | **104** | Machine-readable verdicts in `docs/*_verdicts.json` |

## 5GC end-to-end

The `core` profile reuses the radio and cell configuration and adds the N2/N3 path through the all-in-one Open5GS container that ships with the OCUDU snapshot. Its default subscriber, DNN and slice already match `src/configs/ue_zmq.conf`, so no subscriber has to be created by hand.

```bash
bash src/scripts/5gc.sh up          # build on first use, then start and wait
make test-core DURATION=20          # gNB + UE + 5GC, checked end to end
bash src/scripts/5gc.sh status      # container, ogstun and AMF socket
bash src/scripts/5gc.sh down        # add --purge to drop the subscriber database too
```

`make test-core` (and `make matrix-core`) passes when the gNB completes NG setup and PDU session resource setup, the UE logs registration accept, PDU session accept and `oaitun_ue1`, and bi-directional user-plane traffic succeeds (ICMP `ping` plus UL and DL `iperf3` or built-in Python TCP transfer against `ogstun`):

```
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
| UE | `oaitun_ue1`, needs `cap_net_admin` |

`make test-core` fails with `AMF not reachable` while the container is down. The UE creates `oaitun_ue1` in the host network namespace, which needs (re-apply after any `make build` that relinks `nr-uesoftmodem`):

```bash
sudo setcap cap_net_admin,cap_net_raw+ep build/oai/nr-uesoftmodem
```

Because the tunnel owns only `10.45.1.2/32`, `ping -I oaitun_ue1 10.45.0.1` works out of the box, while route-based tools need one extra route (`sudo ip route add 10.45.0.0/24 dev oaitun_ue1`). Both ends run on one host, so do not point that route at the container.

Two host details are easy to trip over. The docker CLI copies the proxy settings of `~/.docker/config.json` into every container, which breaks the 127.0.0.0/8 SBI traffic between the Open5GS NFs, so `5gc.sh` clears them on purpose. The build containers also use the host network, which keeps a proxy on `127.0.0.1` reachable; if the base image cannot be pulled directly, pre-tag one from a reachable mirror as `ubuntu:22.04` first.

## Limits

- `make run`, `make test-core`, and `run_ue.sh` target a single fixed baseline (band n78, 20 MHz, 30 kHz, 1T1R). Other bands (n3, n28), bandwidths, MIMO (up to 4T4R), and the CU/DU split are exercised by `make matrix` (RRC only) and `make matrix-core` (with 5GC and bi-directional user-plane payload), one UE per cell.
- The no-core profile keeps `no_core: true` and 1 s timers to cycle RRC quickly; the core profile raises them, so the two are kept apart instead of sharing one file.
- The 5GC runs on the same host as both radio ends, so the link validates the protocol stack rather than RF behaviour or a physically separate packet core.

## Sources

Both snapshots keep their own license notices; the license texts this repository ships are in [LICENSES](LICENSES/). Upstream projects, build artifacts and captured traffic are not distributed here.
