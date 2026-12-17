# CSI-RS Conformance Suite Report

## Runnable CSI-RS Test Cases

| case | dimension | cell | state | detail |
|---|---|---|---|---|
| `csirs_baseline` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.9ms, iperf3 UL 15.23 / DL 38.27 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=466/468 invalid=2 (transition=2) |
| `csirs_disabled` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.9ms, iperf3 UL 15.63 / DL 6.81 Mbps; CSI-RS disabled (no UE RSRP / gNB CSI) |
| `csirs_period_10ms_tdd` | `periodicity` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.7ms, iperf3 UL 14.67 / DL 38.78 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=923/928 invalid=5 (transition=5) |
| `csirs_period_40ms_tdd` | `periodicity` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.7ms, iperf3 UL 15.80 / DL 41.93 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=244/244 |
| `csirs_period_80ms_tdd` | `periodicity` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.8ms, iperf3 UL 14.98 / DL 43.49 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=122/123 |
| `csirs_period_10ms_fdd_10mhz` | `periodicity` | n3 10M/15k 1T1R | **PASS** | ping 3/3 11.1ms, iperf3 UL 28.93 / DL 42.46 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=1323/1329 invalid=6 (transition=6) |
| `csirs_period_20ms_fdd` | `periodicity` | n3 20M/15k 1T1R | **PASS** | ping 3/3 18.5ms, iperf3 UL 33.77 / DL 48.75 Mbps; CSI-RS RSRP=-21dBm CQI=15 RI=1 csi1=461/463 invalid=2 (transition=2) |
| `csirs_period_80ms_fdd` | `periodicity` | n3 20M/15k 1T1R | **PASS** | ping 3/3 16.6ms, iperf3 UL 35.67 / DL 50.33 Mbps; CSI-RS RSRP=-21dBm CQI=15 RI=1 csi1=115/116 invalid=1 (transition=1) |
| `csirs_period_10ms_2port_tdd` | `periodicity` | n78 20M/30k 2T2R | **PASS** | ping 3/3 28.3ms, iperf3 UL 16.64 / DL 52.93 Mbps; CSI-RS RSRP=-24dBm CQI=15 RI=2 csi1=714/719 invalid=5 (transition=5) |
| `csirs_aperiodic_1port_tdd` | `aperiodic_report` | n78 20M/30k 1T1R | **PASS** | ping 3/3 12.8ms, iperf3 UL 16.09 / DL 40.88 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=199/199 |
| `csirs_aperiodic_1port_fdd` | `aperiodic_report` | n3 20M/15k 1T1R | **PASS** | ping 3/3 13.3ms, iperf3 UL 34.41 / DL 55.56 Mbps; CSI-RS RSRP=-21dBm CQI=15 RI=1 csi1=163/163 |
| `csirs_aperiodic_2port_mimo` | `aperiodic_report` | n78 20M/30k 2T2R | **PASS** | ping 3/3 23.2ms, iperf3 UL 17.45 / DL 54.52 Mbps; CSI-RS RSRP=-24dBm CQI=15 RI=2 csi1=166/166 |
| `csirs_aperiodic_4port_mimo` | `aperiodic_report` | n78 20M/30k 4T4R | **PASS** | ping 3/3 35.8ms, iperf3 UL 12.23 / DL 24.11 Mbps; CSI-RS RSRP=-30dBm CQI=15 RI=1 csi1=130/130 |
| `csirs_aperiodic_cqi_table2` | `aperiodic_report` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.4ms, iperf3 UL 15.78 / DL 45.08 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=209/209 |
| `csirs_2port_type1_tdd` | `ports_and_codebook` | n78 20M/30k 2T2R | **PASS** | ping 3/3 21.2ms, iperf3 UL 16.80 / DL 64.47 Mbps; CSI-RS RSRP=-24dBm CQI=15 RI=2 csi1=363/367 invalid=3 (transition=3) |
| `csirs_2port_type1_fdd` | `ports_and_codebook` | n3 20M/15k 2T2R | **PASS** | ping 3/3 26.8ms, iperf3 UL 33.06 / DL 34.59 Mbps; CSI-RS RSRP=-27dBm CQI=15 RI=2 csi1=325/328 invalid=3 (transition=3) |
| `csirs_4port_type1_tdd` | `ports_and_codebook` | n78 20M/30k 4T4R | **PASS** | ping 3/3 32.2ms, iperf3 UL 11.73 / DL 21.49 Mbps; CSI-RS RSRP=-30dBm CQI=15 RI=1 csi1=259/263 invalid=3 (transition=3) |
| `csirs_4port_type1_fdd` | `ports_and_codebook` | n3 20M/15k 4T4R | **PASS** | ping 3/3 25.3ms, iperf3 UL 15.88 / DL 15.72 Mbps; CSI-RS RSRP=-34dBm CQI=15 RI=1 csi1=187/192 invalid=4 (transition=4) |
| `csirs_4port_type2_codebook` | `ports_and_codebook` | n78 20M/30k 4T4R | **INCOMPLETE** | CSI-RS detection check failed (Type-II not negotiated (UE does not support the Type-II codebook)) |
| `csirs_4port_max_rank_2` | `ports_and_codebook` | n78 20M/30k 4T4R | **PASS** | ping 3/3 38.0ms, iperf3 UL 11.86 / DL 23.06 Mbps; CSI-RS RSRP=-30dBm CQI=15 RI=1 csi1=267/270 invalid=3 (transition=3) |
| `csirs_cqi_table2_qam256` | `cqi_table` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.6ms, iperf3 UL 15.55 / DL 41.94 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=484/485 invalid=1 (transition=1) |
| `csirs_cqi_table3_qam64lowse` | `cqi_table` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.9ms, iperf3 UL 16.69 / DL 42.46 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=482/485 invalid=3 (transition=3) |
| `csirs_cqi_table2_2port_mimo` | `cqi_table` | n78 20M/30k 2T2R | **PASS** | ping 3/3 31.1ms, iperf3 UL 16.69 / DL 51.37 Mbps; CSI-RS RSRP=-24dBm CQI=15 RI=2 csi1=373/376 invalid=3 (transition=3) |
| `csirs_trs_syms_6_10_zp_sym9` | `time_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.2ms, iperf3 UL 15.68 / DL 35.65 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=468/471 invalid=3 (transition=3) |
| `csirs_meas_offset_5_tdd` | `time_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.2ms, iperf3 UL 15.24 / DL 44.55 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=494/497 invalid=3 (transition=3) |
| `csirs_meas_offset_12_tdd` | `time_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.9ms, iperf3 UL 16.95 / DL 40.88 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=488/491 invalid=3 (transition=3) |
| `csirs_tracking_offset_12_tdd` | `time_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.8ms, iperf3 UL 15.72 / DL 42.46 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=470/473 invalid=3 (transition=3) |
| `csirs_zp_offset_5_tdd` | `time_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.5ms, iperf3 UL 15.51 / DL 43.51 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=484/486 invalid=2 (transition=2) |
| `csirs_meas_offset_5_fdd` | `time_domain` | n3 20M/15k 1T1R | **PASS** | ping 3/3 20.8ms, iperf3 UL 24.12 / DL 50.32 Mbps; CSI-RS RSRP=-21dBm CQI=15 RI=1 csi1=446/449 invalid=3 (transition=3) |
| `csirs_tracking_offset_15_fdd` | `time_domain` | n3 20M/15k 1T1R | **PASS** | ping 3/3 14.6ms, iperf3 UL 33.85 / DL 53.99 Mbps; CSI-RS RSRP=-21dBm CQI=15 RI=1 csi1=463/466 invalid=3 (transition=3) |
| `csirs_zp_offset_4_fdd` | `time_domain` | n3 20M/15k 1T1R | **PASS** | ping 3/3 17.5ms, iperf3 UL 33.08 / DL 55.57 Mbps; CSI-RS RSRP=-21dBm CQI=15 RI=1 csi1=446/449 invalid=3 (transition=3) |
| `csirs_pwr_offset_neg8` | `power_offset` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.1ms, iperf3 UL 15.19 / DL 42.45 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=477/478 invalid=1 (transition=1) |
| `csirs_pwr_offset_6` | `power_offset` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.3ms, iperf3 UL 15.70 / DL 40.89 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=479/482 invalid=3 (transition=3) |
| `csirs_pwr_offset_15` | `power_offset` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.1ms, iperf3 UL 14.97 / DL 40.89 Mbps; CSI-RS RSRP=-25dBm CQI=15 RI=1 csi1=482/484 invalid=2 (transition=2) |
| `csirs_pci_5_comb_shift` | `freq_comb_and_scram` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.2ms, iperf3 UL 15.88 / DL 42.46 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=488/491 invalid=3 (transition=3) |
| `csirs_pci_11_comb_shift` | `freq_comb_and_scram` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.5ms, iperf3 UL 16.07 / DL 38.78 Mbps; CSI-RS RSRP=-18dBm CQI=15 RI=1 csi1=491/493 invalid=2 (transition=2) |
| `csirs_2port_pci_5` | `freq_comb_and_scram` | n78 20M/30k 2T2R | **PASS** | ping 3/3 30.0ms, iperf3 UL 16.23 / DL 53.96 Mbps; CSI-RS RSRP=-24dBm CQI=15 RI=2 csi1=363/365 invalid=2 (transition=2) |

Totals: INCOMPLETE 1, PASS 36

## 3GPP CSI-RS Cases OCUDU Cannot Run (14)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `csirs_ports_12_16_24_32` | `ports_and_codebook` | TS 38.211 Table 7.4.1.5.3-1 rows 9..18 (12, 16, 24, 32-port CSI-RS) | `lib/scheduler/config/csi_helper.cpp:292,316,693` | OCUDU csi_helper rejects nof_ports > 8; 12, 16, 24, and 32-port CSI-RS patterns and codebooks are not supported. |
| `csirs_cdm_4_and_8_and_td_cdm` | `cdm_and_mapping` | TS 38.211 Table 7.4.1.5.3-1 rows 5, 7, 8, 10..18 (cdm4-FD2-TD2 and cdm8-FD2-TD4) | `lib/scheduler/config/csi_helper.cpp:399-420` | OCUDU only generates no_CDM (1 port) and fd_CDM2 (2/4/8 ports); time-domain CDM4 and CDM8 CSI-RS patterns are never generated. |
| `csirs_density_dot5_and_partial_bw` | `freq_domain` | TS 38.211 §7.4.1.5.3 (frequency density dot5 even/odd PRBs & partial-BWP CSI-RS) | `lib/scheduler/config/csi_helper.cpp:370,392` | OCUDU hardcodes channel-measurement CSI-RS to freq_density=one across the full BWP; density=dot5 and partial-BWP frequency bands are not configurable. |
| `csirs_subband_cqi_and_pmi` | `reporting` | TS 38.214 §5.2.1.4 (subbandCQI and subbandPMI CSI reporting) | `lib/scheduler/config/csi_helper.cpp:750-751` | OCUDU hardcodes cqi_format_ind=wideband_cqi and pmi_format_ind=wideband_pmi; subband CQI/PMI reporting is not supported. |
| `csirs_semi_persistent_csi_rs_and_reporting` | `reporting` | TS 38.214 §5.2.1.4 (semiPersistent NZP-CSI-RS & MAC-CE activated SP-CSI on PUCCH/PUSCH) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:716-724` | OCUDU CLI11 only allows report_type in {periodic, aperiodic}; semi-persistent CSI-RS and SP-CSI reporting are not supported. |
| `csirs_simultaneous_periodic_and_aperiodic_report` | `reporting` | TS 38.214 §5.2.1.4 (concurrent periodic PUCCH + aperiodic PUSCH CSI-ReportConfigs) | `lib/scheduler/config/csi_helper.cpp:717-718` | OCUDU explicitly asserts 'Simultaneous periodic and aperiodic CSI reporting is not supported'. |
| `csirs_aperiodic_nzp_and_zp_csi_rs` | `time_domain` | TS 38.214 §5.1.6.1.2 / §5.1.4.2 (DCI-triggered aperiodic NZP-CSI-RS & aperiodic ZP-CSI-RS) | `lib/scheduler/config/csi_helper.cpp:290-310,364-377` | OCUDU always configures periodic NZP-CSI-RS and periodic ZP-CSI-RS even when report_type=aperiodic; DCI-triggered aperiodic NZP/ZP-CSI-RS is not supported. |
| `csirs_report_quantities_l1_rsrp_sinr_none` | `reporting` | TS 38.331 CSI-ReportConfig reportQuantity (cri-RSRP, ssb-Index-RSRP, cri-SINR, cri-RI-CQI, none) | `lib/scheduler/config/csi_helper.cpp:747` | OCUDU hardcodes report_qty_type = cri_ri_pmi_cqi; L1-RSRP, L1-SINR, and beam-management report quantities are not configurable. |
| `csirs_type1_multipanel_and_mode2` | `ports_and_codebook` | TS 38.214 §5.2.2.2.1-2 (Type-I codebookMode=2, Type-I Multi-Panel, custom N1/N2 geometries) | `lib/scheduler/config/csi_helper.cpp:662-708` | OCUDU hardcodes Type-I single-panel codebookMode=1 with fixed (N1,N2)=(2,1) for 4 ports and (4,1) for 8 ports. |
| `csirs_type2_subband_amp_and_rel16_etype2` | `ports_and_codebook` | TS 38.214 §5.2.2.2.3-5 (Type-II subbandAmplitude=true, Port Selection, Rel-16 eType-II) | `lib/scheduler/config/csi_helper.cpp:656-657` | OCUDU hardcodes subband_amplitude=false on Rel-15 Type-II and does not support Type-II Port Selection or Rel-16 eType-II. |
| `csirs_group_based_beam_and_p1_repetition` | `beam_management` | TS 38.214 §5.2.1.4 / §5.1.6.1.2 (groupBasedBeamReporting=enabled & NZP-CSI-RS repetition=on/off) | `lib/scheduler/config/csi_helper.cpp:762` | OCUDU hardcodes is_group_based_beam_reporting_enabled=false and exposes no P1/P2/P3 beam-sweeping CSI-RS repetition knob. |
| `csirs_non_standard_slot_periodicities` | `periodicity` | TS 38.331 CSI-ResourcePeriodicityAndOffset (slots4, 5, 8, 16, 32, 64, 320, 640) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:713-715` | OCUDU CLI11 restricts csi_rs_period to {10, 20, 40, 80} ms only. |
| `csirs_custom_scrambling_id_and_power_ss` | `power_offset` | TS 38.331 NZP-CSI-RS-Resource (custom scramblingID 0..1023 & powerControlOffsetSS -3/0/+3/+6 dB) | `lib/scheduler/config/csi_helper.cpp:373` | OCUDU hardcodes scrambling_id = pci and does not expose custom CSI-RS scramblingID or powerControlOffsetSS. |
| `csirs_10ms_period_gt_52_prbs` | `periodicity` | TS 38.214 §5.1.6.1.1 (10 ms CSI-RS period when bandwidth > 52 PRBs) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:385-389` | OCUDU enforces TS 38.214 §5.1.6.1.1 rejecting csi_rs_period=10 ms whenever cell_bw_crbs > 52. |
