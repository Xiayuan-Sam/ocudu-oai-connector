# 3GPP CSI-RS Conformance Test Suite (OCUDU Reference -> OAI nrUE)

This document catalogs the 3GPP NR CSI-RS & CSI reporting test matrix driven by [src/csirs_suite.py](../src/csirs_suite.py), using OCUDU gNB (`34c973a`) as the 3GPP reference standard to exercise OAI nrUE across every CSI-RS dimension exposed by OCUDU, and explicitly records every 3GPP CSI-RS feature that OCUDU itself cannot run.

## How to Run

```bash
# List all runnable cases and OCUDU-unsupported cases
make csirs-list

# Run the full suite in --core mode (Open5GS 5GC + ping + UL/DL iperf3 + 0 HARQ failures)
make csirs-core DURATION=20 PAYLOAD_DURATION=2

# Filter by dimension or case names
make csirs-core DIMENSION=aperiodic_report
make csirs-core CASES=csirs_4port_type1_tdd,csirs_4port_type2_codebook
```

## Pass Standard (`--core` mode)

Every runnable case must achieve:
- NG Setup, RRC Setup, RRC Connected, 5G Registration, PDU Session Established (UE & gNB)
- `oaitun_ue1` interface up, 3/3 ICMP `ping`
- Bi-directional UL & DL `iperf3` payload
- **0 HARQ failures** (no gNB DL NACK / UL CRC KO, no UE DL/UL retransmission)

Enabled cases also require median UE CSI-RS RSRP of at least −60 dBm, median CQI of at least 12, no unavailable CQI samples and RI within the case limits. At least 80% of all logged CSI-Part1 attempts must be binary and nonzero. Zero and invalid payloads (including `2222`) stay in the denominator. The JSON records invalid counts separately during setup and release transitions and during active operation. The disabled case requires zero UE measurements and zero gNB reports.

Periodic reporting needs a nonzero PUCCH report and aperiodic reporting needs a nonzero PUSCH report. The Type-II case also requires an explicit final Type-II selection followed by a report on the expected channel. A Type-I fallback or missing evidence yields `INCOMPLETE` when the link otherwise passes.

The [updated results](CSIRS_RESULTS.md) use 36 archived runs checked against their original verdicts and a fresh core run for `csirs_4port_type1_fdd`, whose local logs differed from the published run. The new run used a 15-second attach timeout and one second of payload per direction.

## Runnable CSI-RS Test Cases (37)

| # | Case | Dimension | 3GPP Reference | Description |
|---:|---|---|---|---|
| 1 | `csirs_baseline` | `baseline` | TS 38.211 Table 7.4.1.5.3-1 | Baseline n78 20 MHz 30 kHz TDD: 1-port NZP-CSI-RS, ZP-CSI-RS, TRS `{4,8}`, CSI-IM, periodic 20 ms |
| 2 | `csirs_disabled` | `baseline` | TS 38.331 | CSI-RS and CSI reporting disabled (`csi_rs_enabled=false`, `nof_cell_csi_res=0`) |
| 3 | `csirs_period_10ms_tdd` | `periodicity` | TS 38.214 §5.1.6.1.1 | n78 30 kHz TDD fast CSI-RS & report periodicity `10 ms` (20 slots, 51 PRBs <= 52) |
| 4 | `csirs_period_40ms_tdd` | `periodicity` | TS 38.331 | n78 30 kHz TDD CSI-RS & report periodicity `40 ms` (80 slots) |
| 5 | `csirs_period_80ms_tdd` | `periodicity` | TS 38.331 | n78 30 kHz TDD CSI-RS & report periodicity `80 ms` (160 slots) |
| 6 | `csirs_period_10ms_fdd_10mhz` | `periodicity` | TS 38.214 §5.1.6.1.1 | n3 10 MHz 15 kHz FDD (52 PRBs) fast CSI-RS periodicity `10 ms` (`meas=2`, `trs=5`) |
| 7 | `csirs_period_20ms_fdd` | `periodicity` | TS 38.331 | n3 20 MHz 15 kHz FDD CSI-RS periodicity `20 ms` (20 slots) |
| 8 | `csirs_period_80ms_fdd` | `periodicity` | TS 38.331 | n3 20 MHz 15 kHz FDD CSI-RS periodicity `80 ms` (80 slots) |
| 9 | `csirs_period_10ms_2port_tdd` | `periodicity` | TS 38.214 §5.1.6.1.1 | n78 2T2R 30 kHz TDD 2-port `fd-CDM2` CSI-RS at `10 ms` periodicity |
| 10 | `csirs_aperiodic_1port_tdd` | `aperiodic_report` | TS 38.214 §5.2.1.4 | n78 30 kHz TDD aperiodic CSI reporting on PUSCH (1 port) |
| 11 | `csirs_aperiodic_1port_fdd` | `aperiodic_report` | TS 38.214 §5.2.1.4 | n3 15 kHz FDD aperiodic CSI reporting on PUSCH (1 port) |
| 12 | `csirs_aperiodic_2port_mimo` | `aperiodic_report` | TS 38.214 §5.2.1.4 | n78 2T2R TDD aperiodic CSI reporting on PUSCH (2-port Type-I codebook) |
| 13 | `csirs_aperiodic_4port_mimo` | `aperiodic_report` | TS 38.214 §5.2.1.4 | n78 4T4R TDD aperiodic CSI reporting on PUSCH (4-port Type-I codebook) |
| 14 | `csirs_aperiodic_cqi_table2` | `aperiodic_report` | TS 38.214 Table 5.2.2.1-3 | n78 30 kHz TDD aperiodic CSI reporting on PUSCH with 256QAM CQI Table 2 |
| 15 | `csirs_2port_type1_tdd` | `ports_and_codebook` | TS 38.211 row 3 / TS 38.214 §5.2.2.2.1 | n78 2T2R TDD: 2-port `fd-CDM2` NZP-CSI-RS + Type-I single-panel codebook |
| 16 | `csirs_2port_type1_fdd` | `ports_and_codebook` | TS 38.211 row 3 / TS 38.214 §5.2.2.2.1 | n3 2T2R 15 kHz FDD: 2-port `fd-CDM2` NZP-CSI-RS + Type-I single-panel codebook |
| 17 | `csirs_4port_type1_tdd` | `ports_and_codebook` | TS 38.211 row 4 / TS 38.214 §5.2.2.2.1 | n78 4T4R TDD: 4-port `fd-CDM2` NZP-CSI-RS + Type-I `(N1=2, N2=1)` codebook |
| 18 | `csirs_4port_type1_fdd` | `ports_and_codebook` | TS 38.211 row 4 / TS 38.214 §5.2.2.2.1 | n3 4T4R 15 kHz FDD: 4-port `fd-CDM2` NZP-CSI-RS + Type-I `(N1=2, N2=1)` codebook |
| 19 | `csirs_4port_type2_codebook` | `ports_and_codebook` | TS 38.214 §5.2.2.2.3 | n78 4T4R TDD with `type2_codebook_enabled=true` and aperiodic CSI on PUSCH |
| 20 | `csirs_4port_max_rank_2` | `ports_and_codebook` | TS 38.214 §5.2.2.2.1 | n78 4T4R TDD 4-port Type-I codebook with RI restriction `max_rank=2` |
| 21 | `csirs_cqi_table2_qam256` | `cqi_table` | TS 38.214 Table 5.2.2.1-3 | CSI-ReportConfig with CQI Table 2 (`256QAM`) |
| 22 | `csirs_cqi_table3_qam64lowse` | `cqi_table` | TS 38.214 Table 5.2.2.1-4 | CSI-ReportConfig with CQI Table 3 (`qam64LowSE`) |
| 23 | `csirs_cqi_table2_2port_mimo` | `cqi_table` | TS 38.214 Table 5.2.2.1-3 | n78 2T2R TDD with 2-port Type-I CSI and CQI Table 2 (`256QAM`) |
| 24 | `csirs_trs_syms_6_10_zp_sym9` | `time_domain` | TS 38.214 §5.1.6.1.1 | PDSCH `dmrs_additional_position=3` shifting TRS to symbols `{6,10}` and ZP-CSI-RS to symbol `9` |
| 25 | `csirs_meas_offset_5_tdd` | `time_domain` | TS 38.331 | Custom measurement NZP-CSI-RS slot offset `5` on n78 30 kHz TDD |
| 26 | `csirs_meas_offset_12_tdd` | `time_domain` | TS 38.331 | Custom measurement NZP-CSI-RS slot offset `12` on n78 30 kHz TDD |
| 27 | `csirs_tracking_offset_12_tdd` | `time_domain` | TS 38.214 §5.1.6.1.1 | Custom 2-slot TRS burst at `tracking_csi_rs_slot_offset=12` on n78 TDD |
| 28 | `csirs_zp_offset_5_tdd` | `time_domain` | TS 38.331 | Distinct ZP-CSI-RS slot offset (`5`) decoupled from NZP measurement offset (`2`) on TDD |
| 29 | `csirs_meas_offset_5_fdd` | `time_domain` | TS 38.331 | Custom measurement NZP-CSI-RS slot offset `5` on n3 15 kHz FDD |
| 30 | `csirs_tracking_offset_15_fdd` | `time_domain` | TS 38.214 §5.1.6.1.1 | Custom 2-slot TRS burst at `tracking_csi_rs_slot_offset=15` on n3 15 kHz FDD |
| 31 | `csirs_zp_offset_4_fdd` | `time_domain` | TS 38.331 | Distinct ZP-CSI-RS slot offset (`4`) decoupled from NZP measurement offset (`2`) on FDD |
| 32 | `csirs_pwr_offset_neg8` | `power_offset` | TS 38.214 §5.2.2.3.1 | NZP-CSI-RS `powerControlOffset = -8 dB` (minimum) |
| 33 | `csirs_pwr_offset_6` | `power_offset` | TS 38.214 §5.2.2.3.1 | NZP-CSI-RS `powerControlOffset = +6 dB` |
| 34 | `csirs_pwr_offset_15` | `power_offset` | TS 38.214 §5.2.2.3.1 | NZP-CSI-RS `powerControlOffset = +15 dB` (maximum) |
| 35 | `csirs_pci_5_comb_shift` | `freq_comb_and_scram` | TS 38.211 §7.4.1.5.3 | `PCI=5` shifting 1-port NZP comb to `k0=5`, ZP group 2, and `scramblingID=5` |
| 36 | `csirs_pci_11_comb_shift` | `freq_comb_and_scram` | TS 38.211 §7.4.1.5.3 | `PCI=11` shifting 1-port NZP comb to max `k0=11` and `scramblingID=11` |
| 37 | `csirs_2port_pci_5` | `freq_comb_and_scram` | TS 38.211 §7.4.1.5.3 | `2T2R PCI=5` shifting 2-port `fd-CDM2` comb to highest RE pair and `scramblingID=5` |

## 3GPP CSI-RS Cases OCUDU Cannot Run (14)

| # | Case | Dimension | 3GPP Reference | OCUDU Source Constraint | Reason |
|---:|---|---|---|---|---|
| 1 | `csirs_ports_12_16_24_32` | `ports_and_codebook` | TS 38.211 rows 9..18 | `csi_helper.cpp:292,316,693` | Rejects `nof_ports > 8`; 12/16/24/32-port CSI-RS unsupported. |
| 2 | `csirs_cdm_4_and_8_and_td_cdm` | `cdm_and_mapping` | TS 38.211 rows 5, 7, 8, 10..18 | `csi_helper.cpp:399-420` | Only generates `no_CDM` (1p) and `fd_CDM2` (2/4/8p); no CDM4 or CDM8. |
| 3 | `csirs_density_dot5_and_partial_bw` | `freq_domain` | TS 38.211 §7.4.1.5.3 | `csi_helper.cpp:370,392` | Hardcodes `freq_density=one` across full BWP; no `dot5` or partial-BWP CSI-RS. |
| 4 | `csirs_subband_cqi_and_pmi` | `reporting` | TS 38.214 §5.2.1.4 | `csi_helper.cpp:750-751` | Hardcodes `wideband_cqi` & `wideband_pmi`; no subband reporting. |
| 5 | `csirs_semi_persistent_csi_rs_and_reporting` | `reporting` | TS 38.214 §5.2.1.4 | `du_high_config_cli11_schema.cpp:716-724` | Only `{periodic, aperiodic}`; no MAC-CE activated SP-CSI-RS or SP-CSI. |
| 6 | `csirs_simultaneous_periodic_and_aperiodic_report` | `reporting` | TS 38.214 §5.2.1.4 | `csi_helper.cpp:717-718` | Asserts simultaneous periodic and aperiodic reporting is not supported. |
| 7 | `csirs_aperiodic_nzp_and_zp_csi_rs` | `time_domain` | TS 38.214 §5.1.6.1.2 / §5.1.4.2 | `csi_helper.cpp:290-310,364-377` | NZP-CSI-RS and ZP-CSI-RS are always periodic; no DCI-triggered aperiodic NZP/ZP-CSI-RS. |
| 8 | `csirs_report_quantities_l1_rsrp_sinr_none` | `reporting` | TS 38.331 | `csi_helper.cpp:747` | Hardcodes `report_qty_type = cri_ri_pmi_cqi`; no L1-RSRP, L1-SINR, or `none`. |
| 9 | `csirs_type1_multipanel_and_mode2` | `ports_and_codebook` | TS 38.214 §5.2.2.2.1-2 | `csi_helper.cpp:662-708` | Hardcodes Type-I single-panel `codebookMode=1` with fixed `(N1,N2)`. |
| 10 | `csirs_type2_subband_amp_and_rel16_etype2` | `ports_and_codebook` | TS 38.214 §5.2.2.2.3-5 | `csi_helper.cpp:656-657` | Hardcodes `subband_amplitude=false` on Rel-15 Type-II; no Port Selection or Rel-16 eType-II. |
| 11 | `csirs_group_based_beam_and_p1_repetition` | `beam_management` | TS 38.214 §5.2.1.4 | `csi_helper.cpp:762` | Hardcodes `is_group_based_beam_reporting_enabled=false`; no P1/P2/P3 repetition. |
| 12 | `csirs_non_standard_slot_periodicities` | `periodicity` | TS 38.331 | `du_high_config_cli11_schema.cpp:713-715` | Restricts `csi_rs_period` to `{10, 20, 40, 80}` ms only. |
| 13 | `csirs_custom_scrambling_id_and_power_ss` | `power_offset` | TS 38.331 | `csi_helper.cpp:373` | Hardcodes `scrambling_id = pci`; no custom scrambling ID or `powerControlOffsetSS`. |
| 14 | `csirs_10ms_period_gt_52_prbs` | `periodicity` | TS 38.214 §5.1.6.1.1 | `du_high_config_validator.cpp:385-389` | Rejects `csi_rs_period=10 ms` whenever `cell_bw_crbs > 52`. |

## Live Run Results

See [CSIRS_RESULTS.md](CSIRS_RESULTS.md) and [csirs_verdicts.json](csirs_verdicts.json) for the live `--core` results against OAI nrUE.
