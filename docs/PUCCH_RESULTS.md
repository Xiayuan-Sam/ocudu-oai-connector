# PUCCH Conformance Suite Report

## Runnable PUCCH Test Cases

| case | dimension | cell | state | detail |
|---|---|---|---|---|
| `pucch_baseline` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.2ms, iperf3 UL 14.70 / DL 39.31 Mbps |
| `pucch_f0_f2_base` | `format_0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.6ms, iperf3 UL 16.40 / DL 42.98 Mbps |
| `pucch_f0_intraslot_hop` | `format_0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.4ms, iperf3 UL 15.17 / DL 42.46 Mbps |
| `pucch_f0_common_0` | `format_0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 13.3ms, iperf3 UL 16.94 / DL 40.88 Mbps |
| `pucch_f0_common_2` | `format_0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.2ms, iperf3 UL 15.61 / DL 41.93 Mbps |
| `pucch_f0_f2_15k_fdd` | `format_0` | n3 20M/15k 1T1R | **PASS** | ping 3/3 20.2ms, iperf3 UL 33.67 / DL 51.35 Mbps |
| `pucch_f1_occ_enabled` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.5ms, iperf3 UL 17.15 / DL 38.26 Mbps |
| `pucch_f1_cs_1` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.5ms, iperf3 UL 18.40 / DL 44.56 Mbps |
| `pucch_f1_cs_6` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.6ms, iperf3 UL 16.19 / DL 40.36 Mbps |
| `pucch_f1_cs_12` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.3ms, iperf3 UL 15.13 / DL 41.40 Mbps |
| `pucch_f1_intraslot_hop` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.9ms, iperf3 UL 16.11 / DL 38.79 Mbps |
| `pucch_f1_common_3` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.5ms, iperf3 UL 14.91 / DL 42.44 Mbps |
| `pucch_f1_common_7` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.7ms, iperf3 UL 16.32 / DL 40.36 Mbps |
| `pucch_f1_common_15` | `format_1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.3ms, iperf3 UL 15.76 / DL 40.88 Mbps |
| `pucch_f2_2rb` | `format_2` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.3ms, iperf3 UL 14.42 / DL 44.54 Mbps |
| `pucch_f2_4rb` | `format_2` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.4ms, iperf3 UL 16.69 / DL 36.68 Mbps |
| `pucch_f2_payload_24` | `format_2` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.6ms, iperf3 UL 15.73 / DL 40.37 Mbps |
| `pucch_f2_cr_dot08` | `format_2` | n78 20M/30k 1T1R | **PASS** | ping 3/3 12.2ms, iperf3 UL 16.54 / DL 40.89 Mbps |
| `pucch_f2_cr_dot60` | `format_2` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.8ms, iperf3 UL 15.99 / DL 37.22 Mbps |
| `pucch_f2_intraslot_hop` | `format_2` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=5, discards=1) |
| `pucch_f3_base` | `format_3` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, discards=204, UE DL retx=2242) |
| `pucch_f3_2rb` | `format_3` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, discards=228, UE DL retx=2469) |
| `pucch_f3_4rb` | `format_3` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, discards=199, UE DL retx=2228) |
| `pucch_f3_intraslot_hop` | `format_3` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, discards=226, UE DL retx=2480) |
| `pucch_f3_add_dmrs` | `format_3` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, discards=202, UE DL retx=2231) |
| `pucch_f3_pi2bpsk` | `format_3` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, discards=44, UE DL retx=1591) |
| `pucch_f3_15k_fdd` | `format_3` | n3 20M/15k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, UE DL retx=153) |
| `pucch_f4_occ_len2` | `format_4` | n78 20M/30k 1T1R | **FAIL** | unexpected exit codes [-8, 0] |
| `pucch_f4_occ_len4` | `format_4` | n78 20M/30k 1T1R | **FAIL** | unexpected exit codes [-8, 0] |
| `pucch_f4_intraslot_hop` | `format_4` | n78 20M/30k 1T1R | **FAIL** | unexpected exit codes [-8, 0] |
| `pucch_f4_add_dmrs` | `format_4` | n78 20M/30k 1T1R | **FAIL** | unexpected exit codes [-8, 0] |
| `pucch_f4_pi2bpsk` | `format_4` | n78 20M/30k 1T1R | **FAIL** | unexpected exit codes [-8, 0] |
| `pucch_f4_15k_fdd` | `format_4` | n3 20M/15k 1T1R | **FAIL** | unexpected exit codes [-8, 0] |
| `pucch_f1_f2_srs_12sym` | `srs_coexistence` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.6ms, iperf3 UL 15.26 / DL 41.94 Mbps |
| `pucch_f1_f3_srs_12sym` | `srs_coexistence` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1, discards=207, UE DL retx=2336) |
| `pucch_sr_period_5ms` | `sr_and_pool` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.5ms, iperf3 UL 14.67 / DL 35.64 Mbps |
| `pucch_sr_period_80ms` | `sr_and_pool` | n78 20M/30k 1T1R | **PASS** | ping 3/3 32.4ms, iperf3 UL 15.65 / DL 24.12 Mbps |
| `pucch_sr_period_2ms_15k_fdd` | `sr_and_pool` | n3 20M/15k 1T1R | **PASS** | ping 3/3 10.4ms, iperf3 UL 36.67 / DL 53.45 Mbps |
| `pucch_res_set_8_edge2` | `sr_and_pool` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.4ms, iperf3 UL 16.05 / DL 37.74 Mbps |
| `pucch_min_k1_2_30k_tdd` | `timing_k1` | n78 20M/30k 1T1R | **FAIL** | nrUE aborted: In nr_ue_process_dci_dl_10() /home/jinshang/Codes/ocudu_oai_connector/build/oai-src/openair2/LAYER2/NR_MAC_UE/nr_ue_procedures.c:1208 PD |
| `pucch_min_k1_1_15k_fdd` | `timing_k1` | n3 20M/15k 1T1R | **FAIL** | nrUE aborted: In nr_ue_pusch_scheduler() /home/jinshang/Codes/ocudu_oai_connector/build/oai-src/openair2/LAYER2/NR_MAC_UE/nr_ue_scheduler.c:2853 Slot  |
| `pucch_rep2_f1_f2` | `repetition` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.0ms, iperf3 UL 15.06 / DL 44.02 Mbps |
| `pucch_rep4_f1_f3` | `repetition` | n78 20M/30k 1T1R | **INCOMPLETE** | DL payload transfer failed (DL iperf3 failed: Command '['iperf3', '-c', '10.45.1.1', '-B', '10.45.1.2', '-p', '5202', '-t', '2', '--connect-timeout',  |
| `pucch_rep2_f1_f4` | `repetition` | n78 20M/30k 1T1R | **FAIL** | unexpected exit codes [-8, 0] |
| `pucch_pw_ctrl_cl_p0_neg80` | `power_control` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.6ms, iperf3 UL 14.89 / DL 42.46 Mbps |

Totals: FAIL 9, INCOMPLETE 10, PASS 26

## 3GPP PUCCH Cases OCUDU Cannot Run (11)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `pucch_formats_f0_and_f3_or_f4` | `format_combinations` | TS 38.213 §9.2.1 (PUCCH Set 0 Format 0 paired with Set 1 Format 3 or Format 4) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1359-1374` | OCUDU CLI11 only permits {f0_and_f2, f1_and_f2, f1_and_f3, f1_and_f4}; combining short Format 0 with long Format 3 or Format 4 is rejected. |
| `pucch_group_and_sequence_hopping` | `sequence_hopping` | TS 38.211 §6.3.2.2.1 (pucch-GroupHopping = enable/disable and hoppingId) | `lib/scheduler/config/ran_cell_config_helper.cpp:254` | OCUDU hardcodes pucch_cfg_common->group_hopping = pucch_group_hopping::NEITHER and exposes neither group/sequence hopping nor hoppingId. |
| `pucch_semistatic_harq_ack_codebook` | `harq_codebook` | TS 38.213 §9.1.2 (Type-1 semi-static HARQ-ACK codebook) | `lib/scheduler/config/ue_configuration.cpp:162` | OCUDU hardcodes pdsch_harq_ack_cb to dynamic (Type-2) and does not expose semi-static Type-1 HARQ-ACK codebook configuration. |
| `pucch_custom_nrof_symbols_and_start_sym` | `time_domain` | TS 38.211 Table 6.3.2.1-1 (1-sym F0/F2, arbitrary 4..13-sym F1/F3/F4 & startingSymbolIndex) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:980,995,1019,1040,1070` | OCUDU fixes F0/F2 to 2 symbols and F1/F3/F4 to all non-SRS UL symbols (14 or 14-N_SRS); 1-symbol F0/F2 and arbitrary 4..13-symbol dedicated allocations are not configurable. |
| `pucch_interslot_freq_hopping` | `frequency_hopping` | TS 38.213 §9.2.6 (interslotFrequencyHopping for multi-slot PUCCH F1/F3/F4) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1388-1484` | OCUDU only exposes intra-slot frequency hopping (f*_intraslot_freq_hop) and has no inter-slot frequency hopping knob for repeated PUCCH. |
| `pucch_resource_sets_2_and_3` | `resource_sets` | TS 38.213 §9.2.1 (PUCCH Resource Sets 2 and 3 for UCI payloads > N_2 / > N_3) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:945-946` | OCUDU only generates 2 HARQ-ACK PUCCH Resource Sets per UE (Set 0 for <=2 bits, Set 1 for >2 bits); Sets 2 and 3 are not supported. |
| `pucch_mixed_common_vs_dedicated_format` | `common_set` | TS 38.213 Table 9.2.1-1 (independent pucch-ResourceCommon vs dedicated Set 0 format) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:955-967` | OCUDU restricts pucch_resource_common to {0..2} when Set 0 is Format 0 and {3..15} when Set 0 is Format 1; mixed common/dedicated formats are rejected. |
| `pucch_simultaneous_harq_csi_and_pusch` | `uci_multiplexing` | TS 38.213 §9.2.5 (simultaneousHARQ-ACK-CSI toggle & simultaneousPUCCH-PUSCH) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1318-1551` | OCUDU does not expose toggles for disabling simultaneousHARQ-ACK-CSI or enabling simultaneous PUCCH+PUSCH transmission. |
| `pucch_custom_k1_list_and_non_numerical_k1` | `timing_k1` | TS 38.213 §9.2.3 (explicit dl-DataToUL-ACK list, K1=0, K1>7, Rel-16 non-numerical K1) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config.h:549-552` | OCUDU auto-derives dl-DataToUL-ACK from min_k1 in [1..7] (fallback scheduler caps max K1=7) and does not support K1=0, explicit K1 tables, or non-numerical K1. |
| `pucch_multi_csi_and_subslot_pucch` | `rel16_enhancements` | TS 38.213 §9.2.5 / §9.2.3 (multi-CSI-PUCCH-ResourceList & Rel-16 sub-slot PUCCH) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1318-1551` | OCUDU has no configuration for multi-CSI-PUCCH-ResourceList or Rel-16 sub-slot (2-symbol/7-symbol) PUCCH for URLLC. |
| `pucch_f4_occ_disable_knob` | `format_4` | TS 38.211 §6.3.2.6.3 (PUCCH Format 4 OCC multiplexing across UEs on same PRB) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_translators.cpp:1269-1276` | OCUDU parses --f4_enable_occ in CLI11 but does not pass it into pucch_f4_params; only f4_occ_length {2, 4} is wired to the scheduler. |
