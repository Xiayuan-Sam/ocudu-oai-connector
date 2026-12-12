# OCUDU OAI Connector

The OCUDU gNB and the OAI nrUE exchange complex IQ samples over local ZeroMQ/TCP instead of radios, so one host can drive both stacks. Two milestones are covered here: the UE finds the OCUDU cell in band n78 and reaches `RRC_CONNECTED`, and the same link attaches to a local Open5GS to exercise NAS registration, PDU session setup and the GTP-U user plane.

```
OAI nrUE (ZMQ device)  <-- DL/UL IQ over TCP loopback -->  OCUDU gNB (ZMQ radio)
```

Both sides run unpatched upstream code: the connector only adds the build options, the configuration pair and the scripts that start, stop and check the link.

## Layout

```text
repo_ocudu/ocudu-main/                    # pinned snapshot, not tracked
repo_oai/openairinterface5g-develop/      # pinned snapshot, not tracked
src/
  configs/gnb_zmq_n78_20mhz.yml           # cell: n78, 20 MHz, 30 kHz, PCI 1, 1T1R, no_core
  configs/gnb_zmq_with_core.yml           # overlay: AMF, NG-U and the timers a core needs
  configs/ue_zmq.conf                     # nrUE config incl. the soft SIM subscriber
  scripts/prepare.py                      # verify snapshots, stage build sources
  scripts/build.sh                        # build gNB and nrUE with the ZMQ radio
  scripts/5gc.sh                          # build, start, inspect and remove Open5GS
  scripts/run_gnb.sh, run_ue.sh           # start one side by hand
  scripts/ue_zmq_stub.py                  # fake UE peer: validates the sockets without OAI
  scripts/verify.sh                       # refuse test targets before a finished build
  link.py                                 # run one isolated link, check it, stop it
  tests/                                  # offline unit tests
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
paths above, preserving symlinks. The directories are treated as read-only inputs: their content digest is checked against the lock file on every build, and `build/` gets disposable copies. See [docs/SOURCES.md](docs/SOURCES.md).

Required: Linux, Bash, GNU Make, Git, flock, CMake, Ninja, a C/C++ toolchain, Python 3.10+ and the native build dependencies of both sides (ZeroMQ, mbedTLS, libconfig, and an asn1c that satisfies OAI). This machine uses `/opt/asn1c/bin/asn1c`; set `MBEDTLS_DIR` for a non-system mbedTLS. `python3 -m pip install -r requirements.txt`.

## Quick start

```bash
make check                 # verify both snapshots and the staging workflow
make build JOBS=14         # stage the sources and build the gNB + nrUE
make run DURATION=10       # one link, then a PASS/INCOMPLETE verdict
```

`make run` allocates two free loopback ports, starts the gNB, starts the UE with the mirrored ports, waits `DURATION` seconds, stops both and checks the logs:

```
ok   RRC setup (gNB)
ok   RRC connected (UE)
PASS
```

`make unit` runs the offline tests. `make clean` removes `build/`.

The ZMQ wiring is checked without OAI by `src/scripts/ue_zmq_stub.py`: it binds the UL socket, answers the gNB's sample requests and can dump or inject samples, which is the quickest way to tell a radio problem from a UE problem.

## 5GC end-to-end

The `core` profile reuses the radio and cell configuration and adds the N2/N3 path through the all-in-one Open5GS container that ships with the OCUDU snapshot. Its default subscriber, DNN and slice already match `src/configs/ue_zmq.conf`, so no subscriber has to be created by hand.

```bash
bash src/scripts/5gc.sh up          # build on first use, then start and wait
make test-core DURATION=20          # gNB + UE + 5GC, checked end to end
bash src/scripts/5gc.sh status      # container, ogstun and AMF socket
bash src/scripts/5gc.sh down        # add --purge to drop the subscriber database too
```

`make test-core` passes when the gNB completes NG setup and the PDU session resource setup, and the UE logs the registration accept, the PDU session accept and the `oaitun_ue1` address:

```
ok   RRC setup (gNB)
ok   RRC connected (UE)
ok   NG setup (gNB/AMF)
ok   registration accept (UE)
ok   PDU session accept (UE)
ok   PDU session setup (gNB)
ok   UE tunnel
PASS
```

| Element | Value |
|---|---|
| Docker network | `open5gsnet 10.53.1.0/24`, host address `10.53.1.1` |
| AMF / UPF | `10.53.1.2`, SCTP 38412 and UDP 2152 |
| gNB binding | `cu_cp.amf.bind_addrs` and `cu_up.ngu.socket.bind_addr` = `10.53.1.1` |
| Subscriber | IMSI `001010123456780`, DNN `internet`, SST 1, UE IPv4 `10.45.1.2` |
| UE | `oaitun_ue1`, needs `cap_net_admin` |

`make test-core` fails with `AMF not reachable` while the container is down. The UE creates `oaitun_ue1` in the host network namespace, which needs:

```bash
sudo setcap cap_net_admin,cap_net_raw+ep build/oai/nr-uesoftmodem
```

Because the tunnel owns only `10.45.1.2/32`, `ping -I oaitun_ue1 10.45.0.1` works out of the box, while route-based tools need one extra route (`sudo ip route add 10.45.0.0/24 dev oaitun_ue1`). Both ends run on one host, so do not point that route at the container.

Two host details are easy to trip over. The docker CLI copies the proxy settings of `~/.docker/config.json` into every container, which breaks the 127.0.0.0/8 SBI traffic between the Open5GS NFs, so `5gc.sh` clears them on purpose. The build containers also use the host network, which keeps a proxy on `127.0.0.1` reachable; if the base image cannot be pulled directly, pre-tag one from a reachable mirror as `ubuntu:22.04` first.

## Limits

- Band n78, 20 MHz, 30 kHz, one cell, one UE, one antenna. UE flags are fixed in `run_ue.sh`.
- The no-core profile keeps `no_core: true` and 1 s timers to cycle RRC quickly; the core profile raises them, so the two are kept apart instead of sharing one file.
- The 5GC runs on the same host as both radio ends, so the link validates the protocol stack rather than RF behaviour or a physically separate packet core.

## Sources

Both snapshots keep their own license notices; the license texts this repository ships are in [LICENSES](LICENSES/). Upstream projects, build artifacts and captured traffic are not distributed here.
