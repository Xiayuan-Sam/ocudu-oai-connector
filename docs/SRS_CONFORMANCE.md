# 3GPP SRS Conformance Test Suite (OCUDU Reference -> OAI nrUE)

This document catalogs the 3GPP NR SRS test matrix driven by [src/srs_suite.py](../src/srs_suite.py), using OCUDU gNB (`34c973a`) as the 3GPP reference standard to exercise OAI nrUE across every SRS dimension exposed by OCUDU, and explicitly records every 3GPP SRS feature that OCUDU itself cannot run.

## How to Run

```bash
# List all runnable cases and OCUDU-unsupported cases
make srs-list

# Run the full suite in --core mode (Open5GS 5GC + ping + UL/DL iperf3 + 0 HARQ failures)
make srs-core DURATION=20 PAYLOAD_DURATION=2

# Filter by dimension or case names
make srs-core DIMENSION=tx_comb
make srs-core CASES=srs_periodic_baseline,srs_aperiodic_tdd_30k
```

## Pass Standard (`--core` mode)

Every runnable case must achieve:
- NG Setup, RRC Setup, RRC Connected, 5G Registration, PDU Session Established (UE & gNB)
- `oaitun_ue1` interface up, 3/3 ICMP `ping`
- Bi-directional UL & DL `iperf3` payload
- **0 HARQ failures** (no gNB DL NACK / UL CRC KO, no UE DL/UL retransmission)

## Runnable SRS Test Cases (36)

| # | Case | Dimension | 3GPP Reference | Description |
|---:|---|---|---|---|
| 1 | `srs_disabled_baseline` | `baseline` | TS 38.331 | Baseline n78 20 MHz 30 kHz TDD with SRS disabled |
| 2 | `srs_periodic_baseline` | `resource_type` | TS 38.211 §6.4.1.4 | n78 30 kHz TDD periodic SRS baseline (comb2, 1 sym, `max_sym=2`, 40 ms) |
| 3 | `srs_periodic_fdd_15k` | `resource_type` | TS 38.211 §6.4.1.4 | n3 20 MHz 15 kHz FDD periodic SRS (comb2, 1 sym, 40 ms) |
| 4 | `srs_aperiodic_tdd_30k` | `resource_type` | TS 38.214 §6.2.1 | n78 30 kHz TDD aperiodic SRS (prohibit time 40 ms, trigger=1, offset=7) |
| 5 | `srs_aperiodic_fdd_15k` | `resource_type` | TS 38.214 §6.2.1 | n3 20 MHz 15 kHz FDD aperiodic SRS (prohibit time 40 ms) |
| 6 | `srs_aperiodic_20ms_tdd` | `resource_type` | TS 38.214 §6.2.1 | n78 30 kHz TDD aperiodic SRS with minimum 20 ms prohibit time |
| 7 | `srs_comb4_periodic_tdd` | `tx_comb` | TS 38.211 §6.4.1.4.3 | n78 30 kHz TDD periodic SRS with transmission comb `n4` |
| 8 | `srs_comb4_periodic_fdd` | `tx_comb` | TS 38.211 §6.4.1.4.3 | n3 15 kHz FDD periodic SRS with transmission comb `n4` |
| 9 | `srs_comb4_aperiodic_tdd` | `tx_comb` | TS 38.211 §6.4.1.4.3 | n78 30 kHz TDD aperiodic SRS with transmission comb `n4` |
| 10 | `srs_comb4_2sym_tdd` | `tx_comb` | TS 38.211 §6.4.1.4.3 | n78 30 kHz TDD periodic SRS comb `n4` with 2 symbols (symbols 12..13) |
| 11 | `srs_1sym_max1_tdd` | `time_symbols` | TS 38.211 §6.4.1.4.1 | Periodic 1-symbol SRS at symbol 13 (`max_nof_sym_per_slot=1`) |
| 12 | `srs_2sym_max2_tdd` | `time_symbols` | TS 38.211 §6.4.1.4.1 | Periodic 2-symbol SRS resource (symbols 12..13) |
| 13 | `srs_4sym_max4_tdd` | `time_symbols` | TS 38.211 §6.4.1.4.1 | Periodic 4-symbol SRS resource (symbols 10..13) |
| 14 | `srs_1sym_max6_tdd` | `time_symbols` | TS 38.211 §6.4.1.4.1 | Periodic 1-symbol SRS with max 6 symbols reserved per UL slot (symbols 8..13) |
| 15 | `srs_2sym_aperiodic_tdd` | `time_symbols` | TS 38.211 §6.4.1.4.1 | Aperiodic 2-symbol SRS resource (symbols 12..13) |
| 16 | `srs_4sym_periodic_fdd` | `time_symbols` | TS 38.211 §6.4.1.4.1 | n3 15 kHz FDD periodic 4-symbol SRS resource (symbols 10..13) |
| 17 | `srs_period_5ms_tdd` | `periodicity` | TS 38.331 | Fast periodic SRS `period_ms=5.0` (10 slots at 30 kHz TDD) |
| 18 | `srs_period_10ms_tdd` | `periodicity` | TS 38.331 | Periodic SRS `period_ms=10.0` (20 slots at 30 kHz TDD) |
| 19 | `srs_period_80ms_tdd` | `periodicity` | TS 38.331 | Periodic SRS `period_ms=80.0` (160 slots at 30 kHz TDD) |
| 20 | `srs_period_320ms_tdd` | `periodicity` | TS 38.331 | Sparse periodic SRS `period_ms=320.0` (640 slots at 30 kHz TDD) |
| 21 | `srs_period_2ms_fdd` | `periodicity` | TS 38.331 | Very fast FDD periodic SRS `period_ms=2.0` (every 2 slots at 15 kHz) |
| 22 | `srs_period_160ms_fdd` | `periodicity` | TS 38.331 | Long FDD periodic SRS `period_ms=160.0` (160 slots at 15 kHz) |
| 23 | `srs_csrs_0_4rb` | `bw_and_shift` | TS 38.211 Table 6.4.1.4.3-1 | Narrowest 4-PRB SRS bandwidth (`c_srs=0`, `freq_domain_shift=0`) |
| 24 | `srs_csrs_4_16rb_shift16` | `bw_and_shift` | TS 38.211 Table 6.4.1.4.3-1 | Mid-BWP 16-PRB SRS (`c_srs=4`, `freq_domain_shift=16`) |
| 25 | `srs_csrs_8_28rb_shift10` | `bw_and_shift` | TS 38.211 Table 6.4.1.4.3-1 | 28-PRB SRS shifted inward (`c_srs=8`, `freq_domain_shift=10` -> `[10..38)`) |
| 26 | `srs_csrs_12_48rb_shift2` | `bw_and_shift` | TS 38.211 Table 6.4.1.4.3-1 | Near-full-BWP 48-PRB SRS (`c_srs=12`, `freq_domain_shift=2` -> `[2..50)`) |
| 27 | `srs_csrs_23_96rb_fdd` | `bw_and_shift` | TS 38.211 Table 6.4.1.4.3-1 | Wide 96-PRB SRS on n3 20 MHz 15 kHz FDD (`c_srs=23`, `shift=5` -> `[5..101)`) |
| 28 | `srs_2port_comb2_periodic` | `multi_port` | TS 38.211 §6.4.1.4.2 | n78 2T2R TDD periodic 2-port SRS with comb `n2` |
| 29 | `srs_2port_comb4_periodic` | `multi_port` | TS 38.211 §6.4.1.4.2 | n78 2T2R TDD periodic 2-port SRS with comb `n4` |
| 30 | `srs_2port_comb2_aperiodic` | `multi_port` | TS 38.211 §6.4.1.4.2 | n78 2T2R TDD aperiodic 2-port SRS with comb `n2` |
| 31 | `srs_2port_2sym_periodic` | `multi_port` | TS 38.211 §6.4.1.4.2 | n78 2T2R TDD periodic 2-port 2-symbol SRS |
| 32 | `srs_cs_reuse_4_comb2` | `reuse_and_power` | TS 38.211 §6.4.1.4.2 | Periodic SRS comb `n2` with `cyclic_shift_reuse=4` |
| 33 | `srs_cs_reuse_6_comb4` | `reuse_and_power` | TS 38.211 §6.4.1.4.2 | Periodic SRS comb `n4` with `cyclic_shift_reuse=6` |
| 34 | `srs_seq_id_reuse_15_pci5` | `reuse_and_power` | TS 38.211 §6.4.1.4.2 | Periodic SRS with `PCI=5` and `sequence_id_reuse=15` |
| 35 | `srs_p0_neg60` | `reuse_and_power` | TS 38.213 §7.3.1 | Periodic SRS with elevated open-loop power target `p0=-60` dBm |
| 36 | `srs_p0_neg100` | `reuse_and_power` | TS 38.213 §7.3.1 | Periodic SRS with reduced open-loop power target `p0=-100` dBm |

## 3GPP SRS Cases OCUDU Cannot Run (12)

| # | Case | Dimension | 3GPP Reference | OCUDU Source Constraint | Reason |
|---:|---|---|---|---|---|
| 1 | `srs_semi_persistent_type` | `resource_type` | TS 38.214 §6.2.1 | `du_high_config_cli11_schema.cpp:1555-1557` | Only `{disabled, periodic, aperiodic}`; MAC-CE semi-persistent SRS unsupported. |
| 2 | `srs_usage_non_codebook_beam_antenna_switching` | `usage` | TS 38.331 | `serving_cell_config_validator.cpp:166` | Enforces `usage == codebook`; `nonCodebook`, `beamManagement`, and `antennaSwitching` rejected. |
| 3 | `srs_frequency_hopping_bsrs_gt_0` | `freq_hopping` | TS 38.211 §6.4.1.4.3 | `serving_cell_config_validator.cpp:201-203` | Enforces `b_srs == 0` and hardcodes `b_hop = 0`; sub-band frequency hopping unsupported. |
| 4 | `srs_group_and_sequence_hopping` | `sequence_hopping` | TS 38.211 §6.4.1.4.2 | `serving_cell_config_factory.cpp:114` | Hardcodes `grp_or_seq_hop = neither`. |
| 5 | `srs_repetition_factor_gt_1` | `time_symbols` | TS 38.211 §6.4.1.4.3 | `serving_cell_config_factory.cpp:102` | Hardcodes `rept_factor = n1`; multi-symbol repetition `R=2, 4` unavailable. |
| 6 | `srs_multiple_resources_and_sets` | `resource_sets` | TS 38.331 | `serving_cell_config_validator.cpp:158-165` | Enforces 1 SRS resource (`id=0`) and 1 SRS resource set per UE. |
| 7 | `srs_tx_comb_8_rel16` | `tx_comb` | TS 38.211 §6.4.1.4.3 | `du_high_config_cli11_schema.cpp:1603` | Restricts `tx_comb` to `{2, 4}`; Rel-16 `n8` unsupported. |
| 8 | `srs_aperiodic_prohibit_lt_20ms` | `periodicity` | TS 38.214 §6.2.1 | `du_high_config_validator.cpp:1167-1170` | Minimum aperiodic SRS prohibit time is 20 ms. |
| 9 | `srs_30khz_period_2560ms` | `periodicity` | TS 38.331 | `du_high_config_validator.cpp:1162-1165` | Caps 30 kHz SCS SRS periodicity at `1280 ms` (2560 slots). |
| 10 | `srs_custom_alpha_tpc_and_spatial_relation` | `power_control` | TS 38.213 §7.3.1 | `du_high_config_cli11_schema.cpp:1553-1624` | Only `p0` is exposed; `alpha`, TPC state, and `spatialRelationInfo` unavailable. |
| 11 | `srs_explicit_comb_offset_and_cyclic_shift` | `tx_comb` | TS 38.211 §6.4.1.4.2 | `serving_cell_config_factory.cpp:98-99` | Hardcodes `tx_comb_offset=0, tx_comb_cyclic_shift=0` for the first UE. |
| 12 | `srs_custom_aperiodic_slot_offset_and_trigger` | `resource_type` | TS 38.331 | `serving_cell_config_factory.cpp:122,139` | Hardcodes `aperiodic_srs_res_trigger = 1` and `slot_offset = 7`. |

## Live Run Results

See [SRS_RESULTS.md](SRS_RESULTS.md) and [srs_verdicts.json](srs_verdicts.json) for the live `--core` results against OAI nrUE.
