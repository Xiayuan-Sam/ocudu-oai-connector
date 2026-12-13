# PDSCH Conformance Suite Report

## Runnable PDSCH Test Cases

| case | dimension | cell | state | detail |
|---|---|---|---|---|
| `pdsch_baseline` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.9ms, iperf3 UL 15.49 / DL 36.69 Mbps |
| `pdsch_fdra_type0_rbg1` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.2ms, iperf3 UL 16.20 / DL 40.36 Mbps |
| `pdsch_fdra_type0_rbg2` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.6ms, iperf3 UL 15.07 / DL 40.35 Mbps |
| `pdsch_fdra_type0_rbg2_40m` | `fdra` | n78 40M/30k 1T1R | **PASS** | ping 3/3 24.9ms, iperf3 UL 21.73 / DL 42.98 Mbps |
| `pdsch_fdra_dynamic_switch_rbg1` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.1ms, iperf3 UL 15.37 / DL 37.73 Mbps |
| `pdsch_fdra_dynamic_switch_rbg2` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.4ms, iperf3 UL 16.12 / DL 38.26 Mbps |
| `pdsch_fdra_rb_window_upper` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.5ms, iperf3 UL 15.44 / DL 21.48 Mbps |
| `pdsch_fdra_rb_window_mid` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.6ms, iperf3 UL 16.33 / DL 20.97 Mbps |
| `pdsch_fdra_narrow_max4rb` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.6ms, iperf3 UL 16.27 / DL 3.15 Mbps |
| `pdsch_fdra_min10_max20rb` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.8ms, iperf3 UL 15.74 / DL 16.25 Mbps |
| `pdsch_vrb_interleave_l2` | `vrb_interleave` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.7ms, iperf3 UL 14.46 / DL 40.36 Mbps |
| `pdsch_vrb_interleave_l4` | `vrb_interleave` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.1ms, iperf3 UL 15.15 / DL 39.31 Mbps |
| `pdsch_vrb_interleave_l2_15k` | `vrb_interleave` | n3 20M/15k 1T1R | **PASS** | ping 3/3 15.3ms, iperf3 UL 33.88 / DL 50.31 Mbps |
| `pdsch_mcs_qam64_qpsk` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.6ms, iperf3 UL 16.50 / DL 4.19 Mbps |
| `pdsch_mcs_qam64_16qam` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.2ms, iperf3 UL 16.01 / DL 17.82 Mbps |
| `pdsch_mcs_qam64_64qam_max28` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.1ms, iperf3 UL 15.82 / DL 42.45 Mbps |
| `pdsch_mcs_qam256_high` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.5ms, iperf3 UL 17.80 / DL 37.74 Mbps |
| `pdsch_mcs_qam64lowse` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.7ms, iperf3 UL 15.53 / DL 16.78 Mbps |
| `pdsch_mcs_fixed_sib1_rar_9` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.1ms, iperf3 UL 15.97 / DL 42.98 Mbps |
| `pdsch_dmrs_add_pos_0` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.7ms, iperf3 UL 15.99 / DL 46.66 Mbps |
| `pdsch_dmrs_add_pos_1` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 24.0ms, iperf3 UL 16.98 / DL 41.94 Mbps |
| `pdsch_dmrs_add_pos_3` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.1ms, iperf3 UL 15.71 / DL 37.73 Mbps |
| `pdsch_dmrs_pos3_add_pos_1` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.8ms, iperf3 UL 15.09 / DL 36.69 Mbps |
| `pdsch_tdra_s1_l13` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.9ms, iperf3 UL 17.25 / DL 42.97 Mbps |
| `pdsch_tdra_s3_l11` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.6ms, iperf3 UL 14.66 / DL 37.74 Mbps |
| `pdsch_tdra_special_slot_6dl` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.0ms, iperf3 UL 15.98 / DL 42.45 Mbps |
| `pdsch_tdra_rep_2_cqi15` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.1ms, iperf3 UL 15.10 / DL 43.51 Mbps |
| `pdsch_harq_2_procs` | `harq` | n78 20M/30k 1T1R | **PASS** | ping 3/3 24.5ms, iperf3 UL 17.79 / DL 11.01 Mbps |
| `pdsch_harq_4_procs` | `harq` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.2ms, iperf3 UL 16.47 / DL 16.78 Mbps |
| `pdsch_harq_8_procs` | `harq` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.7ms, iperf3 UL 15.83 / DL 27.78 Mbps |
| `pdsch_harq_rv_0_only` | `harq` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.9ms, iperf3 UL 15.13 / DL 41.94 Mbps |
| `pdsch_harq_rv_0321` | `harq` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.7ms, iperf3 UL 14.91 / DL 40.88 Mbps |
| `pdsch_mimo_2t2r_rank1` | `mimo` | n78 20M/30k 2T2R | **PASS** | ping 3/3 24.3ms, iperf3 UL 17.22 / DL 36.16 Mbps |
| `pdsch_mimo_2t2r_rank2` | `mimo` | n78 20M/30k 2T2R | **PASS** | ping 3/3 27.8ms, iperf3 UL 17.28 / DL 56.60 Mbps |
| `pdsch_mimo_4t4r_rank2` | `mimo` | n78 20M/30k 4T4R | **PASS** | ping 3/3 38.0ms, iperf3 UL 11.92 / DL 21.49 Mbps |
| `pdsch_mimo_4t4r_rank4` | `mimo` | n78 20M/30k 4T4R | **PASS** | ping 3/3 38.0ms, iperf3 UL 11.83 / DL 22.01 Mbps |
| `pdsch_csirs_mux_disabled` | `rate_match` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.2ms, iperf3 UL 16.25 / DL 40.35 Mbps |
| `pdsch_dc_offset_outside` | `dc_offset` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.1ms, iperf3 UL 15.42 / DL 39.32 Mbps |
| `pdsch_dc_offset_sc12` | `dc_offset` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.8ms, iperf3 UL 15.75 / DL 41.41 Mbps |

Totals: PASS 39

## 3GPP PDSCH Cases OCUDU Cannot Run (13)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `pdsch_mapping_type_b` | `tdra` | TS 38.214 §5.1.2.1 (PDSCH Mapping Type B / mini-slot L in {2, 4, 7}) | `lib/scheduler/config/time_domain_resource_helper.cpp:189,218` | OCUDU generate_dedicated_pdsch_td_res_list() only generates sch_mapping_type::typeA allocations. |
| `pdsch_cross_slot_k0_gt_0` | `tdra` | TS 38.214 §5.1.2.1 (cross-slot scheduling k0 > 0) | `lib/scheduler/config/time_domain_resource_helper.cpp:131,184,189,217` | OCUDU explicitly notes 'k0 > 0 not supported yet' and always sets k0 = 0. |
| `pdsch_dmrs_config_type2` | `dmrs` | TS 38.211 §7.4.1.1 (DMRS Configuration Type 2, 6 CDM groups) | `lib/scheduler/config/ue_configuration.cpp:279, du_high_config_cli11_schema.cpp:260-477` | OCUDU hardcodes pdsch_dmrs_A_type = dmrs_config_type::type1 with no YAML option for Type 2. |
| `pdsch_dmrs_double_symbol_len2` | `dmrs` | TS 38.211 §7.4.1.1 (DMRS maxLength=len2 double-symbol DMRS) | `du_high_config_cli11_schema.cpp:260-477` | OCUDU exposes no YAML knob for double-symbol (len2) PDSCH DMRS. |
| `pdsch_custom_scrambling_ids` | `dmrs` | TS 38.211 §7.3.1.1 / §7.4.1.1.1 (dataScramblingIdentityPDSCH, scramblingID0/1) | `du_high_config_cli11_schema.cpp:260-477` | OCUDU exposes no YAML configuration for custom PDSCH data or DMRS scrambling IDs (always uses cell PCI). |
| `pdsch_two_codewords_5_to_8_layers` | `mimo` | TS 38.214 §5.1.3.2 (maxNrofCodeWordsScheduledByDCI=n2, 5..8 spatial layers) | `du_high_config_validator.cpp:348-354, scheduler_cell_config_validator.cpp:373` | OCUDU caps max_rank <= MAX_NOF_LAYERS_PER_CODEWORD (= 4), supporting single codeword only. |
| `pdsch_cbg_retransmission` | `harq` | TS 38.214 §5.1.7 (PDSCH-CodeBlockGroupTransmission, CBGTI/CBGFI in DCI 1_1) | `lib/scheduler/config/ue_configuration.cpp:285, du_high_config_cli11_schema.cpp:260-477` | OCUDU hardcodes cbg_flush_indicator = false and does not implement CBG-based PDSCH retransmissions. |
| `pdsch_dynamic_prb_bundling` | `prb_bundling` | TS 38.214 §5.1.2.3 (prb-BundlingType=dynamicBundling or static n2) | `lib/scheduler/config/ue_configuration.cpp:251, asn1_rrc_config_helpers.cpp:1297-1308` | OCUDU hardcodes dynamic_prb_bundling = false and exposes no YAML option to vary static PRB bundle size. |
| `pdsch_dl_ptrs` | `ptrs` | TS 38.211 §7.4.1.2 (PTRS-DownlinkConfig phase-tracking reference signals) | `du_high_config_cli11_schema.cpp:260-477` | OCUDU exposes no DL PT-RS configuration. |
| `pdsch_xoverhead_tbs_scaling` | `tbs` | TS 38.214 §5.1.3.2 (xOverhead in {xOh6, xOh12, xOh18}) | `du_high_config_cli11_schema.cpp:260-477, asn1_rrc_config_helpers.cpp:2766-2775` | While ASN.1 encoding exists, OCUDU exposes no YAML option to configure PDSCH xOverhead. |
| `pdsch_slot_aggregation_factor` | `tdra` | TS 38.214 §5.1.2.1 (Rel-15 pdsch-AggregationFactor in {n2, n4, n8}) | `du_high_config_cli11_schema.cpp:260-477` | OCUDU exposes Rel-16 TDRA max_nof_rep but not Rel-15 pdsch-AggregationFactor. |
| `pdsch_custom_rate_match_patterns` | `rate_match` | TS 38.214 §5.1.4 (RateMatchPattern RB/symbol bitmaps, LTE-CRS rate matching, aperiodic ZP-CSI-RS) | `du_high_config_cli11_schema.cpp:260-477` | OCUDU exposes no custom rateMatchPattern or LTE-CRS rate-matching configuration. |
| `pdsch_32_harqs_and_disabled_feedback_tn` | `harq` | TS 38.331 Rel-17 (32 DL HARQ processes & harq-FeedbackDisabled on TN bands) | `du_high_config_validator.cpp:362-370` | OCUDU restricts nof_harqs=32 and harq_feedback_disabled strictly to NTN bands. |
