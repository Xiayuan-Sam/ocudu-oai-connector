# PUSCH Conformance Suite Report

## Runnable PUSCH Test Cases

| case | dimension | cell | state | detail |
|---|---|---|---|---|
| `pusch_baseline` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.3ms, iperf3 UL 15.19 / DL 36.17 Mbps |
| `pusch_tp_n78_qam64` | `transform_precoding` | n78 20M/30k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_tp_n78_qam256` | `transform_precoding` | n78 20M/30k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_tp_n78_qam64lowse` | `transform_precoding` | n78 20M/30k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_tp_n78_dmrs_pos0` | `transform_precoding` | n78 20M/30k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_tp_n78_dmrs_pos1` | `transform_precoding` | n78 20M/30k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_tp_n78_dmrs_pos3` | `transform_precoding` | n78 20M/30k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_tp_n78_rb_4_12` | `transform_precoding` | n78 20M/30k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_tp_n3_15k_fdd` | `transform_precoding` | n3 20M/15k 1T1R | **INCOMPLETE** | Msg3 PUSCH was not decoded (crc=KO) |
| `pusch_mcs_qam64_qpsk` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.1ms, iperf3 UL 5.22 / DL 42.98 Mbps |
| `pusch_mcs_qam64_16qam` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.1ms, iperf3 UL 8.78 / DL 38.27 Mbps |
| `pusch_mcs_qam64_64qam_max28` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.9ms, iperf3 UL 15.61 / DL 44.03 Mbps |
| `pusch_mcs_qam256_high` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.5ms, iperf3 UL 15.30 / DL 42.46 Mbps |
| `pusch_mcs_qam64lowse` | `mcs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.4ms, iperf3 UL 7.26 / DL 41.94 Mbps |
| `pusch_dmrs_add_pos_0` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.2ms, iperf3 UL 18.07 / DL 46.65 Mbps |
| `pusch_dmrs_add_pos_1` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 24.3ms, iperf3 UL 15.86 / DL 40.88 Mbps |
| `pusch_dmrs_add_pos_3` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.7ms, iperf3 UL 13.60 / DL 36.69 Mbps |
| `pusch_dmrs_pos3_add_pos_1` | `dmrs` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.9ms, iperf3 UL 14.20 / DL 36.17 Mbps |
| `pusch_fdra_narrow_1_4rb` | `fdra` | n78 20M/30k 1T1R | **INCOMPLETE** | the UE did not receive Registration Accept |
| `pusch_fdra_bounded_10_20rb` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.5ms, iperf3 UL 8.86 / DL 46.64 Mbps |
| `pusch_fdra_upper_20_45` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.6ms, iperf3 UL 10.49 / DL 41.92 Mbps |
| `pusch_fdra_mid_8_30` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.8ms, iperf3 UL 9.44 / DL 39.83 Mbps |
| `pusch_fdra_pucch_dist_4` | `fdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.2ms, iperf3 UL 14.15 / DL 42.98 Mbps |
| `pusch_tdra_min_k2_1` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.4ms, iperf3 UL 16.35 / DL 41.92 Mbps |
| `pusch_tdra_min_k2_2` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.7ms, iperf3 UL 16.46 / DL 43.51 Mbps |
| `pusch_tdra_min_k2_2_15k_fdd` | `tdra` | n3 20M/15k 1T1R | **FAIL** | nrUE aborted: In nr_ue_pusch_scheduler() /home/jinshang/Codes/ocudu_oai_connector/build/oai-src/openair2/LAYER2/NR_MAC_UE/nr_ue_scheduler.c:2864 Slot  |
| `pusch_tdra_periodic_srs_short` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.5ms, iperf3 UL 14.95 / DL 40.89 Mbps |
| `pusch_tdra_rep_2_forced` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.6ms, iperf3 UL 15.40 / DL 42.45 Mbps |
| `pusch_tdra_rep_4_forced` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.9ms, iperf3 UL 15.68 / DL 41.41 Mbps |
| `pusch_tdra_ul_heavy_tdd` | `tdra` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.7ms, iperf3 UL 30.33 / DL 22.54 Mbps |
| `pusch_uci_beta_offsets_high` | `uci_on_pusch` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.6ms, iperf3 UL 14.59 / DL 42.97 Mbps |
| `pusch_harq_rv_0_only` | `harq` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.4ms, iperf3 UL 16.91 / DL 40.37 Mbps |
| `pusch_harq_rv_0321` | `harq` | n78 20M/30k 1T1R | **PASS** | ping 3/3 24.2ms, iperf3 UL 15.31 / DL 38.79 Mbps |
| `pusch_mimo_2t2r_ul_rank2` | `mimo` | n78 20M/30k 2T2R | **PASS** | ping 3/3 20.0ms, iperf3 UL 17.12 / DL 26.74 Mbps |
| `pusch_cg_type1` | `configured_grant` | n78 20M/30k 1T1R | **FAIL** | nrUE aborted: In configure_dedicated_BWP_ul() /home/jinshang/Codes/ocudu_oai_connector/build/oai-src/openair2/LAYER2/NR_MAC_UE/config_ue.c:1869 config |
| `pusch_cg_type2` | `configured_grant` | n78 20M/30k 1T1R | **FAIL** | nrUE aborted: In configure_dedicated_BWP_ul() /home/jinshang/Codes/ocudu_oai_connector/build/oai-src/openair2/LAYER2/NR_MAC_UE/config_ue.c:1869 config |
| `pusch_pw_ctrl_cl_phr_alpha07` | `power_control` | n78 20M/30k 1T1R | **PASS** | ping 3/3 13.2ms, iperf3 UL 16.52 / DL 45.07 Mbps |
| `pusch_ul_freq_shift_7p5khz_n3` | `rf_carrier` | n3 20M/15k 1T1R | **PASS** | ping 3/3 13.8ms, iperf3 UL 30.74 / DL 52.94 Mbps |
| `pusch_ul_dc_offset_outside` | `rf_carrier` | n78 20M/30k 1T1R | **PASS** | ping 3/3 25.6ms, iperf3 UL 15.25 / DL 38.78 Mbps |
| `pusch_ul_dc_offset_sc12` | `rf_carrier` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.0ms, iperf3 UL 17.12 / DL 44.55 Mbps |

Totals: FAIL 3, INCOMPLETE 9, PASS 28

## 3GPP PUSCH Cases OCUDU Cannot Run (13)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `pusch_fdra_type0_and_dynamic_switch` | `fdra` | TS 38.214 §6.1.2.2.1 (PUSCH FDRA Type 0 RBG bitmap and dynamicSwitch) | `du_high_config_cli11_schema.cpp:1027-1316, ue_configuration.cpp:176` | OCUDU exposes no resource_allocation/rbg_size knob for PUSCH (always Type 1 RIV). |
| `pusch_frequency_hopping` | `fdra` | TS 38.214 §6.3 (intra-slot and inter-slot PUSCH frequency hopping) | `du_high_config_cli11_schema.cpp:1027-1316` | OCUDU exposes frequency hopping for PUCCH only, not for PUSCH. |
| `pusch_mapping_type_b_and_rep_type_b` | `tdra` | TS 38.214 §6.1.2.1 (PUSCH Mapping Type B, partial UL slots, Rel-16 Repetition Type B) | `lib/scheduler/config/time_domain_resource_helper.cpp:331-335,374` | OCUDU only generates full-slot/SRS-trimmed Mapping Type A starting at symbol 0 (partial UL slots TODO). |
| `pusch_dmrs_config_type2` | `dmrs` | TS 38.211 §6.4.1.1 (PUSCH DMRS Configuration Type 2, 6 CDM groups) | `lib/scheduler/config/ue_configuration.cpp:203, du_high_config_cli11_schema.cpp:1027-1316` | OCUDU hardcodes pusch_dmrs_A_type = dmrs_config_type::type1 with no YAML option for Type 2. |
| `pusch_dmrs_double_symbol_len2` | `dmrs` | TS 38.211 §6.4.1.1 (PUSCH DMRS maxLength=len2 double-symbol DMRS) | `du_high_config_cli11_schema.cpp:1027-1316` | OCUDU exposes no YAML option for double-symbol (len2) PUSCH DMRS. |
| `pusch_custom_scrambling_and_dmrs_hopping` | `dmrs` | TS 38.211 §6.3.1.1 / §6.4.1.1 (dataScramblingIdentityPUSCH, scramblingID0/1, nPUSCH-Identity, group/sequenceHopping) | `du_high_config_cli11_schema.cpp:1027-1316` | OCUDU exposes no YAML options for custom PUSCH data/DMRS scrambling IDs or DMRS group/sequence hopping. |
| `pusch_non_codebook_and_coherent_subset` | `mimo` | TS 38.214 §6.1.1 (txConfig=nonCodebook, codebookSubset=fully/partialCoherent) | `serving_cell_config_factory.cpp:206, du_high_config_cli11_schema.cpp:1027-1316` | OCUDU defaults to codebook non-coherent TX scheme and exposes no nonCodebook or codebookSubset YAML knob. |
| `pusch_ul_ptrs` | `ptrs` | TS 38.211 §6.4.1.2 (PTRS-UplinkConfig CP-OFDM and DFT-s-OFDM) | `lib/scheduler/config/ue_configuration.cpp:174` | OCUDU hardcodes ptrs_uplink_configured = false; UL PT-RS is not exposed in YAML. |
| `pusch_cbg_retransmission` | `harq` | TS 38.214 §6.1.5 (PUSCH-CodeBlockGroupTransmission, CBGTI in DCI 0_1) | `du_high_config_cli11_schema.cpp:1027-1316` | OCUDU does not implement CBG-based PUSCH retransmissions. |
| `pusch_xoverhead_tbs_scaling` | `tbs` | TS 38.214 §6.1.4.2 (PUSCH xOverhead in {xOh6, xOh12, xOh18}) | `du_high_config_cli11_schema.cpp:1027-1316, asn1_rrc_config_helpers.cpp:2683-2692` | While ASN.1 encoding exists, OCUDU exposes no YAML option to configure PUSCH xOverhead. |
| `pusch_dynamic_uci_beta_offsets` | `uci_on_pusch` | TS 38.213 §9.3 (betaOffsets=dynamic, 2-bit beta-offset indicator in DCI 0_1) | `du_high_config_cli11_schema.cpp:1166-1200` | OCUDU only exposes semi-static UCI-on-PUSCH beta-offset indices. |
| `pusch_harq_count_lt16_or_32_mode_b_tn` | `harq` | TS 38.331 (UL nof_harqs < 16; Rel-17 32 UL HARQs & HARQ Mode B on TN bands) | `du_high_config_cli11_schema.cpp:1060-1066, du_high_config_validator.cpp:508-516` | CLI11 only allows {16, 32} UL HARQs, and validator restricts 32 UL HARQs and HARQ Mode B strictly to NTN bands. |
| `pusch_independent_msg3_vs_dedicated_tp` | `transform_precoding` | TS 38.331 (msg3-transformPrecoder configured independently from dedicated PUSCH transformPrecoder) | `du_high_config_translators.cpp:940,1056` | OCUDU couples both msg3_transform_precoder and dedicated transform_precoding_enabled to a single boolean. |
