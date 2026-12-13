# Configuration matrix: the whole-cell configurations of the OCUDU snapshot

The n78 link and the 5GC end-to-end profile each exercise one cell. This matrix runs every
configuration in `repo_ocudu/ocudu-main/configs/` that describes a whole cell, instead of only
the n78 cell of `src/configs/gnb_zmq_n78_20mhz.yml`.

Two configurations were first attempted and then moved to the skip ledger, because neither can
run in this harness: `gnb_ru_picocom_scb_tdd_n78_20mhz.yml` does not pass the OCUDU cell
validator on its own, and `xnap.yml` binds subnets this host does not carry and needs a second
gNB. They stay in the inventory with that reason instead of appearing as failures.

As in the earlier stages, the two upstream trees stay read-only to this repository: the
snapshots are verified by digest and the case configurations are generated into
`results/matrix/<case>/`, never into the snapshots. `make check` therefore still passes
after a matrix run.

## What runs

| Kind | Files | What it exercises |
|---|---|---|
| cell | 8 | one gNB process per upstream cell configuration: n78 10/20/100 MHz, n28 10 MHz, n3 20 MHz, 1T1R / 2T2R / 4T4R / 4T2R |
| split | 2 | `cu.yml` + `du_rf_b200_tdd_n78_20mhz.yml` as two processes (CU and DU) with F1 over loopback |
| skip | 29 | overlays, CU/DU examples and the two cases above, each with the reason it cannot run here |

The inventory is generated from the directory itself, so a configuration added upstream shows
up in the report instead of being silently ignored:

```bash
python3 src/matrix.py --list
```

## How a case is built

1. **Read the upstream files.** They are only loaded. `cases.py` knows which files belong to
   which case; everything else is a skip.
2. **Resolve the cell.** `cell_cfg` describes the cell, or the `cells:` list overrides single
   properties of it. The PRB count comes from the bandwidth and the SCS (`derive.PRB_TABLE`).
   A cell OAI cannot run is a declared skip, not a failure.
3. **Pick the sample rate.** `derive.RATES` mirrors `get_samplerate_and_bw()` in the OAI
   snapshot; the six-quarter rate is used so the gNB never sees a sampling rate its PRACH
   configuration rejects. Rates above 122.88 Msps are avoided on purpose.
4. **Generate the configuration.** `ru_sdr` and `ru_ofh` are dropped, because the UHD and
   Open Fronthaul examples carry keys such as `clock: gpsdo` that the ZMQ radio rejects, and
   the ZMQ radio is injected with one port per antenna.
5. **Start the gNB, then read what it announces.** The gNB prints its own view of the cell —
   bandwidth, antenna count, DL/UL centre frequencies, PRB count, SCS, `offsetToPointA` and `k_SSB` —
   and the UE command line is derived from that output:
   `-r <PRB> --numerology <mu> --band <n> -C <dl_freq> [--CO <ul_freq - dl_freq>] --ssb <(12*offsetToPointA + k_SSB) / (scs/15)>`
   plus `--ue-nb-ant-tx/--ue-nb-ant-rx` and the matching `uecap_ports<N>.xml` above 1T1R.
6. **Judge by what both sides report.** PASS needs the gNB's RRC setup, the UE's
   `NR_RRC_CONNECTED`, and 0 HARQ failures across both stacks (0 PUSCH `crc=KO`, 0 HARQ
   discards, 0 DL NACKs, 0 UE DL/UL HARQ retransmissions); with `--core`, PASS also requires
   NG setup, NAS registration, PDU session establishment, `oaitun_ue1`, ICMP `ping`, and
   bi-directional UL/DL payload. Anything else keeps the milestone reached, so a failure says
   where the link stopped instead of only that it stopped.

A case that fails is recorded as it is. Nothing in this stage tunes a configuration until it
passes.

## Result of the measured run

Ubuntu 26.04.1 / 14 cores, `make build JOBS=14`, `make matrix DURATION=12`.
The machine-readable record is [validation/config-matrix.json](validation/config-matrix.json).

| case | configuration | cell | state | detail |
|---|---|---|---|---|
| `n78_20mhz_b200` | `gnb_rf_b200_tdd_n78_20mhz.yml` | n78 20 MHz / 30 kHz / 1T1R / 30.72 Msps | PASS | - |
| `n78_custom_cell_properties` | `gnb_custom_cell_properties.yml` | n78 10 MHz / 30 kHz / 1T1R / 15.36 Msps | PASS | - |
| `n78_20mhz_2x2_ofh` | `gnb_ru_rpqn4800e_tdd_n78_20mhz_2x2.yml` | n78 20 MHz / 30 kHz / 2T2R / 30.72 Msps | PASS | - |
| `n78_100mhz_4x2_ofh` | `gnb_ru_ran550_tdd_n78_100mhz_4x2.yml` | n78 100 MHz / 30 kHz / 4T2R / 122.88 Msps | FAIL | nrUE aborts in `verify_ue_cap()`: SRS antenna ports (4) > `nb_antennas_tx` (2) |
| `n78_100mhz_4x4_capacity` | `cell_cfg_mid_band_capacity_layer.yml` | n78 100 MHz / 30 kHz / 4T4R / 122.88 Msps | PASS | - |
| `n28_10mhz_2x2_coverage` | `cell_cfg_low_band_coverage_layer.yml` | n28 10 MHz / 15 kHz / 2T2R / 15.36 Msps | PASS | - |
| `n3_20mhz_fdd_n310` | `gnb_rf_n310_fdd_n3_20mhz.yml` | n3 20 MHz / 15 kHz / 1T1R / 30.72 Msps | PASS | - |
| `n3_20mhz_fdd_b210` | `gnb_rf_b210_fdd_srsUE.yml` | n3 20 MHz / 15 kHz / 1T1R / 30.72 Msps | PASS | requires OAI patches `0001` (CSS) and `0002` (same-size UL+DL DCI) |
| `cu_du_split` | `cu.yml`, `du_rf_b200_tdd_n78_20mhz.yml` | n78 20 MHz / 30 kHz / 1T1R / 30.72 Msps | PASS | F1 setup, RRC setup on the CU, UE connected through the DU |

Totals: PASS 8, FAIL 1, SKIP 29.

## What the failures mean

- **`n78_100mhz_4x2_ofh`** — the cell is 4T2R, so it needs one ZMQ port per antenna
  (4 downlink, 2 uplink), while the nrUE must present the same antenna split. OAI ships
  `uecap_ports1/2/4.xml`, i.e. 1T1R, 2T2R and 4T4R; there is no 4R2T capability file, and
  both directions abort or are rejected when the counts are asymmetric.
- **`n28` and `n3` (FDD, 15 kHz)** — previously failed at Msg3 (`PUSCH crc=KO`, `sinr` around -7 dB
  against +45 dB in TDD). Two separate causes were resolved:

  1. **Missing FDD UL carrier offset (`--CO`)**: OAI `nr-uesoftmodem` precomputes its UL OFDM
     phase-compensation table (`symbol_rotation[1]`) once at startup from
     `ul_CarrierFreq = dl_CarrierFreq + --CO` and does not recompute it from SIB1. On TDD
     (`ul_freq == dl_freq`), the default `--CO 0` matches OCUDU; on FDD (`n3`: -95 MHz,
     `n28`: -55 MHz), leaving `--CO 0` leaves a large symbol-to-symbol phase error across the
     14 PUSCH symbols while single-symbol non-coherent PRACH still detects. Parsing `ul_freq`
     in `src/derive.py` and passing `--CO <ul_freq - dl_freq>` in `src/matrix.py` raises Msg3
     SINR to +42 dB (`crc=OK`) and brings `n28_10mhz_2x2_coverage` and `n3_20mhz_fdd_n310` to
     `PASS` without touching either stack.

     Transform precoding was also ruled out as a cause: none of the cell files enable
     `cell_cfg.pusch.enable_transform_precoding` (default `false`), so both sides run CP-OFDM
     for Msg3; enabling it makes Msg3 SINR drop to -60.9 dB because OAI's `config_ue.c` ignores
     `rach-ConfigCommon.msg3-transformPrecoder` in SIB1.
  2. **OAI UE stopped monitoring `ra-SearchSpace` when `ss2_type: common` (`n3_20mhz_fdd_b210`)**:
     after Msg3 and Msg4 (`NR_RRCSetup`), `gnb_rf_b210_fdd_srsUE.yml` configures SearchSpace #2
     as `common` on CORESET #1. In `openair2/LAYER2/NR_MAC_UE/nr_ue_dci_configuration.c`, OAI
     set `configured_fallback_dci = true` whenever any SearchSpace in `list_SS` was `common`,
     skipping `ra-SearchSpace` (SS #1 on CORESET #0) where OCUDU schedules the Msg5
     `RRCSetupComplete` UL grant (`ss_id=1 format=0_0`). Patching OAI via
     `src/patch/oai/0001-ue-monitor-common-ss-alongside-dedicated-css.patch` (applied only to
     `build/oai-src/` during staging) keeps monitoring the SIB1 CSS unless that exact
     `searchSpaceId` is already configured from `list_SS`, bringing `n3_20mhz_fdd_b210` to `PASS`.
- **`gnb_ru_picocom_scb_tdd_n78_20mhz`** and **`xnap`** are in the skip ledger rather than the
  table: the first does not pass the OCUDU cell validator (`prach_frequency_start=0` puts the
  PRACH occasions and their guard band on top of the PUCCH resources), the second binds
  `10.10.1.0/24` and `10.10.2.0/24`, which this host does not carry, and its peers are other
  gNBs that do not exist here. Both would need work on the upstream configuration or on the
  host, not on the connector.

## Reproduce

```bash
make check                 # snapshots still match versions.yaml
make build JOBS=14         # gnb plus ocu/odu for the split case
make matrix DURATION=12    # all 9 runnable cases, then the skip ledger (no-core RRC mode)
make matrix-core           # attach every case to Open5GS + ping and UL/DL iperf3/TCP
make matrix CASES=n3_20mhz_fdd_n310 DURATION=20
make matrix KIND=cell
```

`make matrix` exits non-zero when a case is FAIL or INCOMPLETE, which is what a validation
entry point should do; the report is written to `results/matrix/matrix.md` and every case
keeps its `gnb.yml`, `gnb.log`, `ue.log` and `verdict.json`.

## Limits

- In default mode (`make matrix`), cases pass on RRC connection without a 5GC; use `--core`
  (`make matrix-core`) with `5gc.sh up` and `setcap` on `nr-uesoftmodem` to verify NG setup,
  NAS registration, PDU session establishment, `ping`, and bi-directional UL/DL throughput.
- One UE per cell. Multi-cell configurations are exercised as far as one UE can attach.
- The ZMQ radio replaces the RF front end, so none of this says anything about RF behaviour.
