# OCUDU OAI Connector

The OCUDU gNB and the OAI nrUE exchange complex IQ samples over local ZeroMQ/TCP instead of radios, so one host can drive both stacks. This stage covers the first milestone only: the OAI UE finds the OCUDU cell in band n78, completes the random access and reaches `RRC_CONNECTED`. No core network is involved yet, so NAS, registration and user-plane traffic are out of scope.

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
  configs/ue_zmq.conf                     # nrUE config (soft SIM arrives with the 5GC stage)
  scripts/prepare.py                      # verify snapshots, stage build sources
  scripts/build.sh                        # build gNB and nrUE with the ZMQ radio
  scripts/run_gnb.sh, run_ue.sh           # start one side by hand
  scripts/ue_zmq_stub.py                  # fake UE peer: validates the sockets without OAI
  scripts/verify.sh                       # refuse test targets before a finished build
  link.py                                 # run one isolated link, check it, stop it
  tests/                                  # offline unit tests
build/                                    # generated, ignored by git
```

## Preparation

Extract the two snapshots listed in [versions.yaml](versions.yaml) into the paths above, preserving symlinks. The directories are treated as read-only inputs: their content digest is checked against the lock file on every build, and `build/` gets disposable copies. See [docs/SOURCES.md](docs/SOURCES.md).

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

## Limits

- Band n78, 20 MHz, 30 kHz, one cell, one UE, one antenna. UE flags are fixed in `run_ue.sh`.
- `no_core: true`: cells activate without an AMF, so the run stops at RRC. NAS, PDU sessions and the user plane come next.
- The gNB still reserves its fixed NG-U port, and `request_pdu_session_timeout`/`inactivity_timer` are set to 1 s to cycle RRC quickly.

## Sources

Both snapshots keep their own license notices; the license texts this repository ships are in [LICENSES](LICENSES/). Upstream projects, build artifacts and captured traffic are not distributed here.
