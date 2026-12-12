# Stage 1: ZeroMQ link, band n78

This record covers the first milestone only: the OAI nrUE attaches to the OCUDU cell in band n78 through the ZeroMQ radio, with both snapshots used unpatched. Nothing beyond `RRC_CONNECTED` is in scope — there is no core network yet.

## Environment

Ubuntu 26.04.1, GCC 15.2, CMake 4.2.3, Ninja 1.13.2, asn1c 0.9.29, mbedTLS 3.6.5, libzmq 4.3.5, Python 3.14.4, 14 cores. Both snapshots match [versions.yaml](../versions.yaml).

## Configuration

| Element | Value |
|---|---|
| Cell | n78, 20 MHz, 30 kHz SCS, 51 PRB, PCI 1, 1T1R, `dl_arfcn` 632628 (3489.42 MHz) |
| Radio | `zmq`, 23.04 Msps, DL on the gNB REP socket, UL on the UE REP socket |
| UE | `nr-uesoftmodem -r 51 --numerology 1 -E --band 78 -C 3489420000 --ssb 0` |
| Core | none, `no_core: true`; cells activate without an AMF |

## Result

| Check | Result | Evidence |
|---|---|---|
| Snapshot digests and staging | passed | `make check` verifies both trees before anything is copied |
| Build | passed | `make build JOBS=14`: OCUDU 1522 targets, OAI 9906 targets |
| Random access | passed | Msg3 decoded with `tbs=11`, PUSCH `crc=OK` |
| RRC setup | passed | gNB `"RRC Setup Procedure" finished successfully`, UE `State = NR_RRC_CONNECTED` |
| Release | passed | gNB `DCCH DL rrcRelease`, UE `Received RRCRelease`, `"UE Removal Routine" finished successfully` |
| Process handling | passed | exit codes `[0, 0]`, no forced kill, 5.2 s to stop both sides |
| Offline tests | passed | `make unit`: 4 tests |

Uplink transport blocks seen on the shared channel: 11, 201 and 544 bytes, all with `crc=OK`; the 544-byte one is the dedicated allocation used after RRC setup.

The measured run is in [validation/attach-n78.json](validation/attach-n78.json).

## Reproduction

```bash
make check
make build JOBS=14
make run DURATION=12
```

A single run prints its log directory and a per-check verdict:

```
ok   RRC setup (gNB)
ok   RRC connected (UE)
PASS
```

## Scope

The ZMQ radio replaces the RF front end, so this proves the sample plumbing, the cell configuration, the PRACH/RAR/Msg3 exchange and RRC setup between the two stacks. It says nothing about real RF behaviour, and because there is no AMF the UE never authenticates, never gets a PDU session and never carries user-plane traffic. Multi-cell, multi-UE and other bands are follow-up work.
