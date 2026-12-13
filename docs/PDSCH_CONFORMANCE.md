# 3GPP PDSCH Conformance Test Plan (OCUDU Reference vs. OAI nrUE)

This document lists all 3GPP Physical Downlink Shared Channel (PDSCH) test cases in [`src/pdsch_suite.py`](../src/pdsch_suite.py) and records every 3GPP PDSCH configuration that the pinned OCUDU gNB snapshot (`34c973a`) cannot run.

## Pass Standard

- In default (no-core) mode: `RRC setup` + `RRC connected` + **`0 HARQ failures`**.
- In `--core` mode (`make pdsch-core`): `NG setup` + `RRC setup` + `RRC connected` + `registration` + `PDU session (UE & gNB)` + `oaitun_ue1` + 3/3 ICMP `ping` + bi-directional UL & DL `iperf3` + **`0 HARQ failures`**.

## Runnable PDSCH Test Cases (39)

| # | Case | Dimension | 3GPP Spec Reference | OCUDU Cell Config |
|---:|---|---|---|---|
| 1 | `pdsch_baseline` | `baseline` | TS 38.214 §5.1 | `n78` 20M/30k: FDRA type1, non-interleaved, `qam256`, `dmrs_add_pos=2`, 16 HARQs |
| 2 | `pdsch_fdra_type0_rbg1` | `fdra` | TS 38.214 §5.1.2.2.1 | `resource_allocation=type0`, `rbg_size=config1` (`P=4` on 51 PRBs) |
| 3 | `pdsch_fdra_type0_rbg2` | `fdra` | TS 38.214 §5.1.2.2.1 | `resource_allocation=type0`, `rbg_size=config2` (`P=8` on 51 PRBs) |
| 4 | `pdsch_fdra_type0_rbg2_40m` | `fdra` | TS 38.214 §5.1.2.2.1 | `n78` 40 MHz (106 PRBs), `resource_allocation=type0`, `rbg_size=config2` (`P=16`) |
| 5 | `pdsch_fdra_dynamic_switch_rbg1` | `fdra` | TS 38.214 §5.1.2.2 | `resource_allocation=dynamic_switch`, `rbg_size=config1` |
| 6 | `pdsch_fdra_dynamic_switch_rbg2` | `fdra` | TS 38.214 §5.1.2.2 | `resource_allocation=dynamic_switch`, `rbg_size=config2` |
| 7 | `pdsch_fdra_rb_window_upper` | `fdra` | TS 38.214 §5.1.2.2.2 | `start_rb=25`, `end_rb=51` (upper-half Type 1 RIV) |
| 8 | `pdsch_fdra_rb_window_mid` | `fdra` | TS 38.214 §5.1.2.2.2 | `start_rb=10`, `end_rb=35` (mid-band Type 1 RIV) |
| 9 | `pdsch_fdra_narrow_max4rb` | `fdra` | TS 38.214 §5.1.2.2.2 | `min_rb_size=1`, `max_rb_size=4` (narrow grants / BG2) |
| 10 | `pdsch_fdra_min10_max20rb` | `fdra` | TS 38.214 §5.1.2.2.2 | `min_rb_size=10`, `max_rb_size=20` |
| 11 | `pdsch_vrb_interleave_l2` | `vrb_interleave` | TS 38.211 §7.3.1.6 | `interleaving_bundle_size=2` (`L=2`, 30 kHz) |
| 12 | `pdsch_vrb_interleave_l4` | `vrb_interleave` | TS 38.211 §7.3.1.6 | `interleaving_bundle_size=4` (`L=4`, 30 kHz) |
| 13 | `pdsch_vrb_interleave_l2_15k` | `vrb_interleave` | TS 38.211 §7.3.1.6 | `n3` 15 kHz FDD (106 PRBs), `interleaving_bundle_size=2` |
| 14 | `pdsch_mcs_qam64_qpsk` | `mcs` | TS 38.214 Table 5.1.3.1-1 | `mcs_table=qam64`, `min_ue_mcs=0`, `max_ue_mcs=4` (QPSK) |
| 15 | `pdsch_mcs_qam64_16qam` | `mcs` | TS 38.214 Table 5.1.3.1-1 | `mcs_table=qam64`, `min_ue_mcs=10`, `max_ue_mcs=16` (16QAM) |
| 16 | `pdsch_mcs_qam64_64qam_max28` | `mcs` | TS 38.214 Table 5.1.3.1-1 | `mcs_table=qam64`, `min_ue_mcs=17`, `max_ue_mcs=28` (64QAM) |
| 17 | `pdsch_mcs_qam256_high` | `mcs` | TS 38.214 Table 5.1.3.1-2 | `mcs_table=qam256`, `min_ue_mcs=20`, `max_ue_mcs=27` (256QAM) |
| 18 | `pdsch_mcs_qam64lowse` | `mcs` | TS 38.214 Table 5.1.3.1-3 | `mcs_table=qam64lowse`, `min_ue_mcs=0`, `max_ue_mcs=15` |
| 19 | `pdsch_mcs_fixed_sib1_rar_9` | `mcs` | TS 38.214 §5.1.3.1 | `fixed_sib1_mcs=9`, `fixed_rar_mcs=9` |
| 20 | `pdsch_dmrs_add_pos_0` | `dmrs` | TS 38.211 Table 7.4.1.1.2-3 | `dmrs_additional_position=0` (front-loaded only) |
| 21 | `pdsch_dmrs_add_pos_1` | `dmrs` | TS 38.211 Table 7.4.1.1.2-3 | `dmrs_additional_position=1` |
| 22 | `pdsch_dmrs_add_pos_3` | `dmrs` | TS 38.211 Table 7.4.1.1.2-3 | `dmrs_additional_position=3` (4 DMRS symbols/slot) |
| 23 | `pdsch_dmrs_pos3_add_pos_1` | `dmrs` | TS 38.211 Table 7.4.1.1.2-3 | `coreset0_index=5` (`dmrs-TypeA-Position=pos3`) + `dmrs_additional_position=1` |
| 24 | `pdsch_tdra_s1_l13` | `tdra` | TS 38.214 Table 5.1.2.1-1 | `coreset0_index=10`, `coreset1_duration=1` (`S=1, L=13`) |
| 25 | `pdsch_tdra_s3_l11` | `tdra` | TS 38.214 Table 5.1.2.1-1 | `coreset0_index=5` (`S=3, L=11`) |
| 26 | `pdsch_tdra_special_slot_6dl` | `tdra` | TS 38.214 §5.1.2.1 | TDD `nof_dl_symbols=6` (`S=2, L=4` short special-slot PDSCH) |
| 27 | `pdsch_tdra_rep_2_cqi15` | `tdra` | TS 38.214 §5.1.2.1 Rel-16 | `max_nof_rep=2`, `cqi_rep_threshold=15.0` |
| 28 | `pdsch_harq_2_procs` | `harq` | TS 38.331 `nrofHARQ-ProcessesForPDSCH=n2` | `nof_harqs=2` |
| 29 | `pdsch_harq_4_procs` | `harq` | TS 38.331 `nrofHARQ-ProcessesForPDSCH=n4` | `nof_harqs=4` |
| 30 | `pdsch_harq_8_procs` | `harq` | TS 38.331 `nrofHARQ-ProcessesForPDSCH=n8` | `nof_harqs=8` |
| 31 | `pdsch_harq_rv_0_only` | `harq` | TS 38.214 §5.1.2.1 | `rv_sequence=[0]` |
| 32 | `pdsch_harq_rv_0321` | `harq` | TS 38.214 §5.1.2.1 | `rv_sequence=[0, 3, 2, 1]` |
| 33 | `pdsch_mimo_2t2r_rank1` | `mimo` | TS 38.214 §5.2.2 | 2T2R, `max_rank=1` |
| 34 | `pdsch_mimo_2t2r_rank2` | `mimo` | TS 38.214 §5.2.2 | 2T2R, `max_rank=2` (2-layer SU-MIMO) |
| 35 | `pdsch_mimo_4t4r_rank2` | `mimo` | TS 38.214 §5.2.2 | 4T4R, `max_rank=2` |
| 36 | `pdsch_mimo_4t4r_rank4` | `mimo` | TS 38.214 §5.2.2 | 4T4R, `max_rank=4` (4-layer SU-MIMO) |
| 37 | `pdsch_csirs_mux_disabled` | `rate_match` | TS 38.214 §5.1.4.2 | `enable_csi_rs_pdsch_multiplexing=false` |
| 38 | `pdsch_dc_offset_outside` | `dc_offset` | TS 38.331 `txDirectCurrentLocation=outside` | `dc_offset="outside"` |
| 39 | `pdsch_dc_offset_sc12` | `dc_offset` | TS 38.331 `txDirectCurrentLocation` | `dc_offset="12"` (+12 subcarriers) |

## 3GPP PDSCH Cases OCUDU Cannot Run (13)

| # | Case | Dimension | 3GPP Reference | OCUDU Source Reference | Reason OCUDU Cannot Run |
|---:|---|---|---|---|---|
| 1 | `pdsch_mapping_type_b` | `tdra` | TS 38.214 §5.1.2.1 (Mapping Type B mini-slot) | `time_domain_resource_helper.cpp:189,218` | Only `sch_mapping_type::typeA` is generated. |
| 2 | `pdsch_cross_slot_k0_gt_0` | `tdra` | TS 38.214 §5.1.2.1 (`k0 > 0`) | `time_domain_resource_helper.cpp:131,184,189,217` | Always `k0 = 0` (`k0 > 0 not supported yet`). |
| 3 | `pdsch_dmrs_config_type2` | `dmrs` | TS 38.211 §7.4.1.1 (`dmrs-Type=type2`) | `ue_configuration.cpp:279` | Hardcoded `dmrs_config_type::type1`; no YAML option. |
| 4 | `pdsch_dmrs_double_symbol_len2` | `dmrs` | TS 38.211 §7.4.1.1 (`maxLength=len2`) | `du_high_config_cli11_schema.cpp:260-477` | Only single-symbol (`len1`) PDSCH DMRS is exposed. |
| 5 | `pdsch_custom_scrambling_ids` | `dmrs` | TS 38.211 §7.3.1.1 (`dataScramblingIdentityPDSCH`, `scramblingID0/1`) | `du_high_config_cli11_schema.cpp:260-477` | Always uses cell PCI; not configurable in YAML. |
| 6 | `pdsch_two_codewords_5_to_8_layers` | `mimo` | TS 38.214 §5.1.3.2 (2 codewords, 5..8 layers) | `du_high_config_validator.cpp:348-354` | Capped at `MAX_NOF_LAYERS_PER_CODEWORD = 4` (1 codeword). |
| 7 | `pdsch_cbg_retransmission` | `harq` | TS 38.214 §5.1.7 (CBGTI/CBGFI) | `ue_configuration.cpp:285` | Hardcoded `cbg_flush_indicator=false`; CBG not implemented. |
| 8 | `pdsch_dynamic_prb_bundling` | `prb_bundling` | TS 38.214 §5.1.2.3 (`dynamicBundling` / static `n2`) | `ue_configuration.cpp:251`, `asn1_rrc_config_helpers.cpp:1297-1308` | Hardcoded `dynamic_prb_bundling=false`; static bundle size not exposed. |
| 9 | `pdsch_dl_ptrs` | `ptrs` | TS 38.211 §7.4.1.2 (`PTRS-DownlinkConfig`) | `du_high_config_cli11_schema.cpp:260-477` | No DL PT-RS YAML configuration. |
| 10 | `pdsch_xoverhead_tbs_scaling` | `tbs` | TS 38.214 §5.1.3.2 (`xOh6`, `xOh12`, `xOh18`) | `du_high_config_cli11_schema.cpp:260-477` | No YAML knob for PDSCH `xOverhead`. |
| 11 | `pdsch_slot_aggregation_factor` | `tdra` | TS 38.214 §5.1.2.1 (Rel-15 `pdsch-AggregationFactor`) | `du_high_config_cli11_schema.cpp:260-477` | Only Rel-16 `max_nof_rep` is exposed. |
| 12 | `pdsch_custom_rate_match_patterns` | `rate_match` | TS 38.214 §5.1.4 (`RateMatchPattern`, LTE-CRS, aperiodic ZP-CSI-RS) | `du_high_config_cli11_schema.cpp:260-477` | Not configurable in YAML. |
| 13 | `pdsch_32_harqs_and_disabled_feedback_tn` | `harq` | TS 38.331 Rel-17 (`nof_harqs=32`, `harq_feedback_disabled` on TN) | `du_high_config_validator.cpp:362-370` | Validator restricts both strictly to NTN bands. |

## Latest Results

See [`docs/PDSCH_RESULTS.md`](PDSCH_RESULTS.md) (Markdown summary) and [`docs/pdsch_verdicts.json`](pdsch_verdicts.json) (structured verdicts) for the recorded `--core` run against OAI nrUE (`39 PASS`, `0 INCOMPLETE`, `0 FAIL`, `13 OCUDU-unsupported`).

## Usage

```bash
make pdsch-list
make pdsch-core
make pdsch-core DIMENSION=fdra
make pdsch-core CASES=pdsch_fdra_type0_rbg1,pdsch_vrb_interleave_l2
```
