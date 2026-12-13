# 3GPP PUSCH Conformance Test Plan (OCUDU Reference vs. OAI nrUE)

This document lists all 3GPP Physical Uplink Shared Channel (PUSCH) test cases in [`src/pusch_suite.py`](../src/pusch_suite.py) and records every 3GPP PUSCH configuration that the pinned OCUDU gNB snapshot (`34c973a`) cannot run.

## Pass Standard

- In default (no-core) mode: `RRC setup` + `RRC connected` + **`0 HARQ failures`**.
- In `--core` mode (`make pusch-core`): `NG setup` + `RRC setup` + `RRC connected` + `registration` + `PDU session (UE & gNB)` + `oaitun_ue1` + 3/3 ICMP `ping` + bi-directional UL & DL `iperf3` + **`0 HARQ failures`**.

## Runnable PUSCH Test Cases (40)

| # | Case | Dimension | 3GPP Spec Reference | OCUDU Cell Config |
|---:|---|---|---|---|
| 1 | `pusch_baseline` | `baseline` | TS 38.214 §6.1 | `n78` 20M/30k: CP-OFDM, Type 1 RIV, `qam64`, `dmrs_add_pos=2`, `min_k2=4` |
| 2 | `pusch_tp_n78_qam64` | `transform_precoding` | TS 38.211 §6.3.1.4 / Table 6.1.4.1-1 | `enable_transform_precoding=true`, `mcs_table=qam64` (pi/2-BPSK + Msg3 TP) |
| 3 | `pusch_tp_n78_qam256` | `transform_precoding` | TS 38.211 §6.3.1.4 / Table 5.1.3.1-2 | `enable_transform_precoding=true`, `mcs_table=qam256` |
| 4 | `pusch_tp_n78_qam64lowse` | `transform_precoding` | TS 38.211 §6.3.1.4 / Table 6.1.4.1-2 | `enable_transform_precoding=true`, `mcs_table=qam64lowse` |
| 5 | `pusch_tp_n78_dmrs_pos0` | `transform_precoding` | TS 38.211 §6.4.1.1.1.2 | `enable_transform_precoding=true`, `dmrs_additional_position=0` |
| 6 | `pusch_tp_n78_dmrs_pos1` | `transform_precoding` | TS 38.211 §6.4.1.1.1.2 | `enable_transform_precoding=true`, `dmrs_additional_position=1` |
| 7 | `pusch_tp_n78_dmrs_pos3` | `transform_precoding` | TS 38.211 §6.4.1.1.1.2 | `enable_transform_precoding=true`, `dmrs_additional_position=3` |
| 8 | `pusch_tp_n78_rb_4_12` | `transform_precoding` | TS 38.211 §6.3.1.4 | `enable_transform_precoding=true`, `min_rb_size=4`, `max_rb_size=12` |
| 9 | `pusch_tp_n3_15k_fdd` | `transform_precoding` | TS 38.211 §6.3.1.4 | `n3` 15 kHz FDD, `enable_transform_precoding=true` |
| 10 | `pusch_mcs_qam64_qpsk` | `mcs` | TS 38.214 Table 5.1.3.1-1 | `mcs_table=qam64`, MCS `[0..9]` (QPSK) |
| 11 | `pusch_mcs_qam64_16qam` | `mcs` | TS 38.214 Table 5.1.3.1-1 | `mcs_table=qam64`, MCS `[10..16]` (16QAM) |
| 12 | `pusch_mcs_qam64_64qam_max28` | `mcs` | TS 38.214 Table 5.1.3.1-1 | `mcs_table=qam64`, MCS `[17..28]` (64QAM) |
| 13 | `pusch_mcs_qam256_high` | `mcs` | TS 38.214 Table 5.1.3.1-2 | `mcs_table=qam256`, MCS `[20..27]` (256QAM) |
| 14 | `pusch_mcs_qam64lowse` | `mcs` | TS 38.214 Table 5.1.3.1-3 | `mcs_table=qam64lowse`, MCS `[0..15]` |
| 15 | `pusch_dmrs_add_pos_0` | `dmrs` | TS 38.211 Table 6.4.1.1.3-3 | `dmrs_additional_position=0` (front-loaded only) |
| 16 | `pusch_dmrs_add_pos_1` | `dmrs` | TS 38.211 Table 6.4.1.1.3-3 | `dmrs_additional_position=1` |
| 17 | `pusch_dmrs_add_pos_3` | `dmrs` | TS 38.211 Table 6.4.1.1.3-3 | `dmrs_additional_position=3` (4 DMRS sym/slot) |
| 18 | `pusch_dmrs_pos3_add_pos_1` | `dmrs` | TS 38.211 Table 6.4.1.1.3-3 | `coreset0_index=5` (`pos3`) + `pusch.dmrs_additional_position=1` |
| 19 | `pusch_fdra_narrow_1_4rb` | `fdra` | TS 38.214 §6.1.2.2.2 | `min_rb_size=1`, `max_rb_size=4` |
| 20 | `pusch_fdra_bounded_10_20rb` | `fdra` | TS 38.214 §6.1.2.2.2 | `min_rb_size=10`, `max_rb_size=20` |
| 21 | `pusch_fdra_upper_20_45` | `fdra` | TS 38.214 §6.1.2.2.2 | `start_rb=20`, `end_rb=45` |
| 22 | `pusch_fdra_mid_8_30` | `fdra` | TS 38.214 §6.1.2.2.2 | `start_rb=8`, `end_rb=30` |
| 23 | `pusch_fdra_pucch_dist_4` | `fdra` | TS 38.214 §6.1.2.2 | `ul_common.min_pucch_pusch_prb_distance=4` |
| 24 | `pusch_tdra_min_k2_1` | `tdra` | TS 38.214 §6.1.2.1 | `min_k2=1` (tightest UL scheduling delay) |
| 25 | `pusch_tdra_min_k2_2` | `tdra` | TS 38.214 §6.1.2.1 | `min_k2=2` (30 kHz TDD) |
| 26 | `pusch_tdra_min_k2_2_15k_fdd` | `tdra` | TS 38.214 §6.1.2.1 | `n3` 15 kHz FDD, `min_k2=2` |
| 27 | `pusch_tdra_periodic_srs_short` | `tdra` | TS 38.214 §6.1.2.1 | `srs.type_enabled=periodic` (SRS-shortened PUSCH `L < 14`) |
| 28 | `pusch_tdra_rep_2_forced` | `tdra` | TS 38.214 §6.1.2.1 Rel-16 | `max_nof_rep=2`, `force_rep=true` |
| 29 | `pusch_tdra_rep_4_forced` | `tdra` | TS 38.214 §6.1.2.1 Rel-16 | `max_nof_rep=4`, `force_rep=true`, `max_nof_harq_retxs=2` |
| 30 | `pusch_tdra_ul_heavy_tdd` | `tdra` | TS 38.214 §6.1.2.1 | UL-heavy TDD `3D1S6U` (multiple `k2` per DL slot) |
| 31 | `pusch_uci_beta_offsets_high` | `uci_on_pusch` | TS 38.212 §6.3.2.4 | `beta_offset_ack_idx_{1,2,3}=15`, `beta_offset_csi_p{1,2}_idx_1=12` |
| 32 | `pusch_harq_rv_0_only` | `harq` | TS 38.214 §6.1.2.1 | `rv_sequence=[0]` |
| 33 | `pusch_harq_rv_0321` | `harq` | TS 38.214 §6.1.2.1 | `rv_sequence=[0, 3, 2, 1]` |
| 34 | `pusch_mimo_2t2r_ul_rank2` | `mimo` | TS 38.214 §6.1.1.1 | 2T2R, `pusch.max_rank=2` |
| 35 | `pusch_cg_type1` | `configured_grant` | TS 38.214 §6.1.2.3 | `cg={periodicity_slots: 10, type2: false, mcs: 10}` |
| 36 | `pusch_cg_type2` | `configured_grant` | TS 38.214 §6.1.2.3 | `cg={periodicity_slots: 10, type2: true, mcs: 10}` |
| 37 | `pusch_pw_ctrl_cl_phr_alpha07` | `power_control` | TS 38.213 §7.1.1 | `enable_cl_loop_pw_control=true`, `enable_phr_bw_adaptation=true`, `alpha=0.7`, `p0=-80` |
| 38 | `pusch_ul_freq_shift_7p5khz_n3` | `rf_carrier` | TS 38.211 §6.3.3.2 | `n3` 15 kHz FDD, `ul_common.freq_shift_7p5khz=true` |
| 39 | `pusch_ul_dc_offset_outside` | `rf_carrier` | TS 38.331 | `pusch.dc_offset="outside"` |
| 40 | `pusch_ul_dc_offset_sc12` | `rf_carrier` | TS 38.331 | `pusch.dc_offset="12"` (+12 SC) |

## 3GPP PUSCH Cases OCUDU Cannot Run (13)

| # | Case | Dimension | 3GPP Reference | OCUDU Source Reference | Reason OCUDU Cannot Run |
|---:|---|---|---|---|---|
| 1 | `pusch_fdra_type0_and_dynamic_switch` | `fdra` | TS 38.214 §6.1.2.2.1 (Type 0 / `dynamicSwitch`) | `du_high_config_cli11_schema.cpp:1027-1316`, `ue_configuration.cpp:176` | No PUSCH FDRA type knob (always Type 1 RIV). |
| 2 | `pusch_frequency_hopping` | `fdra` | TS 38.214 §6.3 (intra/inter-slot PUSCH hopping) | `du_high_config_cli11_schema.cpp:1027-1316` | Frequency hopping is only exposed for PUCCH. |
| 3 | `pusch_mapping_type_b_and_rep_type_b` | `tdra` | TS 38.214 §6.1.2.1 (Mapping Type B, partial UL, Rep Type B) | `time_domain_resource_helper.cpp:331-335,374` | Only full-slot/SRS-trimmed Mapping Type A from symbol 0. |
| 4 | `pusch_dmrs_config_type2` | `dmrs` | TS 38.211 §6.4.1.1 (`dmrs-Type=type2`) | `ue_configuration.cpp:203` | Hardcoded `dmrs_config_type::type1`; no YAML option. |
| 5 | `pusch_dmrs_double_symbol_len2` | `dmrs` | TS 38.211 §6.4.1.1 (`maxLength=len2`) | `du_high_config_cli11_schema.cpp:1027-1316` | Only single-symbol (`len1`) PUSCH DMRS is exposed. |
| 6 | `pusch_custom_scrambling_and_dmrs_hopping` | `dmrs` | TS 38.211 §6.3.1.1 / §6.4.1.1 (`nPUSCH-Identity`, group/seq hopping) | `du_high_config_cli11_schema.cpp:1027-1316` | Not configurable in YAML. |
| 7 | `pusch_non_codebook_and_coherent_subset` | `mimo` | TS 38.214 §6.1.1 (`nonCodebook`, coherent subsets) | `serving_cell_config_factory.cpp:206` | Defaults to codebook non-coherent; not exposed in YAML. |
| 8 | `pusch_ul_ptrs` | `ptrs` | TS 38.211 §6.4.1.2 (`PTRS-UplinkConfig`) | `ue_configuration.cpp:174` | Hardcoded `ptrs_uplink_configured=false`. |
| 9 | `pusch_cbg_retransmission` | `harq` | TS 38.214 §6.1.5 (CBG PUSCH) | `du_high_config_cli11_schema.cpp:1027-1316` | CBG PUSCH not implemented. |
| 10 | `pusch_xoverhead_tbs_scaling` | `tbs` | TS 38.214 §6.1.4.2 (`xOh6`/`12`/`18`) | `du_high_config_cli11_schema.cpp:1027-1316` | No YAML knob for PUSCH `xOverhead`. |
| 11 | `pusch_dynamic_uci_beta_offsets` | `uci_on_pusch` | TS 38.213 §9.3 (`betaOffsets=dynamic`) | `du_high_config_cli11_schema.cpp:1166-1200` | Only semi-static beta-offset indices exposed. |
| 12 | `pusch_harq_count_lt16_or_32_mode_b_tn` | `harq` | TS 38.331 (`nof_harqs < 16`; 32 HARQs & Mode B on TN) | `du_high_config_cli11_schema.cpp:1060-1066`, `du_high_config_validator.cpp:508-516` | CLI11 only accepts `{16, 32}`; 32 & Mode B restricted to NTN. |
| 13 | `pusch_independent_msg3_vs_dedicated_tp` | `transform_precoding` | TS 38.331 (Msg3 vs dedicated `transformPrecoder`) | `du_high_config_translators.cpp:940,1056` | Both coupled to a single boolean `pusch.enable_transform_precoding`. |

## Latest Results

See [`docs/PUSCH_RESULTS.md`](PUSCH_RESULTS.md) (Markdown summary) and [`docs/pusch_verdicts.json`](pusch_verdicts.json) (structured verdicts) for the recorded `--core` run against OAI nrUE (`28 PASS`, `9 INCOMPLETE`, `3 FAIL`, `13 OCUDU-unsupported`).

## Usage

```bash
make pusch-list
make pusch-core
make pusch-core DIMENSION=transform_precoding
make pusch-core CASES=pusch_tp_n78_qam64,pusch_cg_type1
```
