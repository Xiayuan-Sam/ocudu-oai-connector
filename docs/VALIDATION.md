# Validation record: ZeroMQ link, band n78, local 5GC

Two milestones are recorded here. First the OAI nrUE attaches to the OCUDU cell in band n78 through the ZeroMQ radio with both snapshots used unpatched. Then the same link attaches to a local Open5GS, which adds NAS registration, the PDU session and the GTP-U user plane.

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
| Offline tests | passed | `make unit` (snapshot workflow, core profile, and matrix/link derivation) |

Uplink transport blocks seen on the shared channel: 11, 201 and 544 bytes, all with `crc=OK`; the 544-byte one is the dedicated allocation used after RRC setup.

The measured run is in [validation/attach-n78.json](validation/attach-n78.json).

## 5GC end-to-end

The `core` profile layers [gnb_zmq_with_core.yml](../src/configs/gnb_zmq_with_core.yml) on top of the same cell configuration and attaches to the all-in-one Open5GS 2.8.0 container that ships with the OCUDU snapshot (`src/scripts/5gc.sh`). The container default subscriber matches `ue_zmq.conf`, so no manual provisioning is involved.

| Check | Result | Evidence |
|---|---|---|
| NG setup | passed | gNB `"NG Setup Procedure" finished successfully` |
| Registration and NAS security | passed | UE `Received Registration Accept with result 3GPP`, NIA2 integrity, NEA0 ciphering |
| PDU session setup | passed | gNB `"PDU Session Resource Setup Procedure" finished successfully` |
| UE address and tunnel | passed | UE `Received PDU Session Establishment Accept, UE IPv4: 10.45.1.2`, `oaitun_ue1` configured |
| DRB and GTP-U | passed | DRB1 PDCP PDUs plus NG-U `TX PDU`/`RX SDU` with QFI=1 |
| User-plane reachability | passed | `ping -I oaitun_ue1 -c 3 10.45.0.1`: 3/3, 0 % loss, 14.4-18.1 ms |

The measured run is in [validation/core-e2e.json](validation/core-e2e.json).

The two profiles stay separate on purpose: the base config keeps `no_core: true` and the 1 s timers used to cycle RRC quickly, while the overlay enables the AMF and raises `request_pdu_session_timeout` to 5 s and `inactivity_timer` to 60 s. Mixing them would either break the RRC cycling or release the UE before the session exists, so `src/tests/test_project.py` checks that the base config stays core-free, that NG-U binds to the address used towards the AMF, and that PLMN, TAC, SST, DNN and the soft SIM subscriber agree with the overlay.

## Configuration matrix

The third milestone runs every whole-cell configuration of the OCUDU snapshot, not just the
n78 cell: n3 and n28 FDD, n78 at 10, 20 and 100 MHz, 1T1R, 2T2R, 4T4R, 4T2R, and a CU/DU split
over F1 (with non-runnable files such as the XnAP example accounted for in the skip ledger). The measured run is in
[validation/config-matrix.json](validation/config-matrix.json) and the method, the result table
and the analysis of every failure are in [CONFIG_MATRIX.md](CONFIG_MATRIX.md).

## Reproduction

```bash
make check
make build JOBS=14
make run DURATION=12                 # no-core profile
bash src/scripts/5gc.sh up           # needs Docker
make test-core DURATION=20           # with the local 5GC
make matrix DURATION=12              # every whole-cell configuration of the snapshot
```

A single run prints its log directory and a per-check verdict:

```
ok   RRC setup (gNB)
ok   RRC connected (UE)
PASS
```

## Scope

The ZMQ radio replaces the RF front end, so this proves the sample plumbing, the cell configuration, the PRACH/RAR/Msg3 exchange, RRC setup and, with the core profile, registration, PDU session setup and GTP-U transport between the two stacks. It says nothing about real RF behaviour: the 5GC runs on the same host as both radio ends, and no over-the-air path is involved. Other bands and bandwidths are covered by the configuration matrix above; multi-UE, mobility and the physical-layer channel simulations remain follow-up work.
