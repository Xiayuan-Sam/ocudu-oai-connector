# SRS Conformance Suite Report

## Runnable SRS Test Cases

| case | dimension | cell | state | detail |
|---|---|---|---|---|
| `srs_disabled_baseline` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.7ms, iperf3 UL 16.23 / DL 36.17 Mbps; SRS disabled (0 detections) |
| `srs_periodic_baseline` | `resource_type` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.0ms, iperf3 UL 14.89 / DL 35.65 Mbps; SRS 450/452 SNR=53.7dB RSRP=-24.6dB |
| `srs_periodic_fdd_15k` | `resource_type` | n3 20M/15k 1T1R | **PASS** | ping 3/3 15.3ms, iperf3 UL 33.01 / DL 55.02 Mbps; SRS 447/450 SNR=53.6dB RSRP=-25.5dB |
| `srs_aperiodic_tdd_30k` | `resource_type` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.9ms, iperf3 UL 15.38 / DL 39.84 Mbps; SRS 245/245 SNR=52.8dB RSRP=-25.4dB |
| `srs_aperiodic_fdd_15k` | `resource_type` | n3 20M/15k 1T1R | **PASS** | ping 3/3 16.6ms, iperf3 UL 37.00 / DL 53.45 Mbps; SRS 196/196 SNR=53.7dB RSRP=-25.9dB |
| `srs_aperiodic_20ms_tdd` | `resource_type` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.3ms, iperf3 UL 15.17 / DL 39.84 Mbps; SRS 236/236 SNR=52.8dB RSRP=-25.4dB |
| `srs_comb4_periodic_tdd` | `tx_comb` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.6ms, iperf3 UL 14.09 / DL 38.26 Mbps; SRS 466/467 SNR=53.7dB RSRP=-24.6dB |
| `srs_comb4_periodic_fdd` | `tx_comb` | n3 20M/15k 1T1R | **PASS** | ping 3/3 22.9ms, iperf3 UL 29.93 / DL 53.98 Mbps; SRS 457/460 SNR=53.4dB RSRP=-25.5dB |
| `srs_comb4_aperiodic_tdd` | `tx_comb` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.6ms, iperf3 UL 15.14 / DL 41.41 Mbps; SRS 245/245 SNR=52.8dB RSRP=-25.4dB |
| `srs_comb4_2sym_tdd` | `tx_comb` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.5ms, iperf3 UL 14.28 / DL 41.40 Mbps; SRS 471/472 SNR=53.2dB RSRP=-24.6dB |
| `srs_1sym_max1_tdd` | `time_symbols` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.2ms, iperf3 UL 15.10 / DL 39.32 Mbps; SRS 475/477 SNR=53.7dB RSRP=-24.6dB |
| `srs_2sym_max2_tdd` | `time_symbols` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.9ms, iperf3 UL 15.61 / DL 39.84 Mbps; SRS 494/496 SNR=53.2dB RSRP=-24.6dB |
| `srs_4sym_max4_tdd` | `time_symbols` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.0ms, iperf3 UL 14.78 / DL 41.41 Mbps; SRS 465/467 SNR=53.3dB RSRP=-24.6dB |
| `srs_1sym_max6_tdd` | `time_symbols` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.2ms, iperf3 UL 16.78 / DL 38.79 Mbps; SRS 479/480 SNR=53.7dB RSRP=-24.6dB |
| `srs_2sym_aperiodic_tdd` | `time_symbols` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.7ms, iperf3 UL 14.91 / DL 43.51 Mbps; SRS 248/248 SNR=52.6dB RSRP=-25.4dB |
| `srs_4sym_periodic_fdd` | `time_symbols` | n3 20M/15k 1T1R | **PASS** | ping 3/3 20.0ms, iperf3 UL 36.14 / DL 52.40 Mbps; SRS 430/433 SNR=53.0dB RSRP=-25.5dB |
| `srs_period_5ms_tdd` | `periodicity` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.2ms, iperf3 UL 13.24 / DL 41.40 Mbps; SRS 1955/1960 SNR=53.7dB RSRP=-24.6dB |
| `srs_period_10ms_tdd` | `periodicity` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.5ms, iperf3 UL 14.17 / DL 41.92 Mbps; SRS 944/948 SNR=53.7dB RSRP=-24.6dB |
| `srs_period_80ms_tdd` | `periodicity` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.3ms, iperf3 UL 16.37 / DL 41.93 Mbps; SRS 121/122 SNR=53.7dB RSRP=-24.6dB |
| `srs_period_320ms_tdd` | `periodicity` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.9ms, iperf3 UL 15.92 / DL 43.51 Mbps; SRS 31/31 SNR=53.7dB RSRP=-24.6dB |
| `srs_period_2ms_fdd` | `periodicity` | n3 20M/15k 1T1R | **PASS** | ping 3/3 20.2ms, iperf3 UL 24.35 / DL 57.12 Mbps; SRS 4274/4303 SNR=53.6dB RSRP=-25.5dB |
| `srs_period_160ms_fdd` | `periodicity` | n3 20M/15k 1T1R | **PASS** | ping 3/3 13.4ms, iperf3 UL 15.93 / DL 54.51 Mbps; SRS 52/52 SNR=53.6dB RSRP=-25.5dB |
| `srs_csrs_0_4rb` | `bw_and_shift` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.1ms, iperf3 UL 15.36 / DL 40.88 Mbps; SRS 494/496 SNR=55.9dB RSRP=-15.8dB |
| `srs_csrs_4_16rb_shift16` | `bw_and_shift` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.9ms, iperf3 UL 15.28 / DL 39.30 Mbps; SRS 482/484 SNR=54.2dB RSRP=-20.6dB |
| `srs_csrs_8_28rb_shift10` | `bw_and_shift` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.1ms, iperf3 UL 15.66 / DL 38.80 Mbps; SRS 473/474 SNR=53.1dB RSRP=-23.0dB |
| `srs_csrs_12_48rb_shift2` | `bw_and_shift` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.6ms, iperf3 UL 16.13 / DL 40.37 Mbps; SRS 476/478 SNR=52.9dB RSRP=-25.4dB |
| `srs_csrs_23_96rb_fdd` | `bw_and_shift` | n3 20M/15k 1T1R | **PASS** | ping 3/3 20.9ms, iperf3 UL 33.20 / DL 57.65 Mbps; SRS 441/444 SNR=53.4dB RSRP=-25.5dB |
| `srs_2port_comb2_periodic` | `multi_port` | n78 20M/30k 2T2R | **PASS** | ping 3/3 26.8ms, iperf3 UL 22.14 / DL 58.69 Mbps; SRS 351/353 SNR=46.5dB RSRP=-33.6dB |
| `srs_2port_comb4_periodic` | `multi_port` | n78 20M/30k 2T2R | **PASS** | ping 3/3 25.5ms, iperf3 UL 22.59 / DL 56.07 Mbps; SRS 350/352 SNR=47.7dB RSRP=-30.6dB |
| `srs_2port_comb2_aperiodic` | `multi_port` | n78 20M/30k 2T2R | **PASS** | ping 3/3 23.2ms, iperf3 UL 25.57 / DL 59.75 Mbps; SRS 181/181 SNR=45.6dB RSRP=-34.4dB |
| `srs_2port_2sym_periodic` | `multi_port` | n78 20M/30k 2T2R | **PASS** | ping 3/3 24.5ms, iperf3 UL 24.98 / DL 60.28 Mbps; SRS 348/350 SNR=48.4dB RSRP=-30.6dB |
| `srs_cs_reuse_4_comb2` | `reuse_and_power` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.6ms, iperf3 UL 15.43 / DL 40.88 Mbps; SRS 489/490 SNR=50.9dB RSRP=-27.6dB |
| `srs_cs_reuse_6_comb4` | `reuse_and_power` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.7ms, iperf3 UL 15.29 / DL 41.40 Mbps; SRS 487/489 SNR=53.7dB RSRP=-24.6dB |
| `srs_seq_id_reuse_15_pci5` | `reuse_and_power` | n78 20M/30k 1T1R | **PASS** | ping 3/3 24.6ms, iperf3 UL 15.37 / DL 39.83 Mbps; SRS 472/474 SNR=53.6dB RSRP=-24.6dB |
| `srs_p0_neg60` | `reuse_and_power` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.0ms, iperf3 UL 15.40 / DL 42.45 Mbps; SRS 491/493 SNR=53.7dB RSRP=-24.6dB |
| `srs_p0_neg100` | `reuse_and_power` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.8ms, iperf3 UL 16.00 / DL 39.83 Mbps; SRS 487/488 SNR=53.7dB RSRP=-24.6dB |

Totals: PASS 36

## 3GPP SRS Cases OCUDU Cannot Run (12)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `srs_semi_persistent_type` | `resource_type` | TS 38.214 §6.2.1 (semiPersistent SRS activated/deactivated by MAC-CE) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1555-1557` | OCUDU CLI11 only allows type_enabled in {disabled, periodic, aperiodic}; semi-persistent SRS is not supported. |
| `srs_usage_non_codebook_beam_antenna_switching` | `usage` | TS 38.331 SRS-ResourceSet usage (nonCodebook, beamManagement, antennaSwitching) | `lib/scheduler/config/serving_cell_config_validator.cpp:166` | OCUDU explicitly enforces VERIFY(srs_res_set_usage == srs_usage::codebook); non-codebook, beam management, and antenna switching usages are rejected. |
| `srs_frequency_hopping_bsrs_gt_0` | `freq_hopping` | TS 38.211 §6.4.1.4.3 (sub-band SRS frequency hopping with B_SRS in {1,2,3}, b_hop < B_SRS) | `lib/scheduler/config/serving_cell_config_validator.cpp:201-203` | OCUDU enforces VERIFY(srs_res.freq_hop.b_srs == 0) and hardcodes b_hop = 0 (serving_cell_config_factory.cpp:112-113); SRS frequency hopping is not supported. |
| `srs_group_and_sequence_hopping` | `sequence_hopping` | TS 38.211 §6.4.1.4.2 (groupOrSequenceHopping = groupHopping / sequenceHopping) | `lib/scheduler/config/serving_cell_config_factory.cpp:114` | OCUDU hardcodes grp_or_seq_hop = neither and exposes no knob for SRS group or sequence hopping. |
| `srs_repetition_factor_gt_1` | `time_symbols` | TS 38.211 §6.4.1.4.3 (SRS repetitionFactor R in {2, 4}) | `lib/scheduler/config/serving_cell_config_factory.cpp:102` | OCUDU hardcodes res_mapping.rept_factor = n1; multi-symbol SRS repetition (R=2, R=4) is not configurable. |
| `srs_multiple_resources_and_sets` | `resource_sets` | TS 38.331 SRS-Config (multiple SRS-Resources & multiple SRS-ResourceSets per UE) | `lib/scheduler/config/serving_cell_config_validator.cpp:158-165` | OCUDU enforces srs_res_list.size() == 1 (id=0) and 1 resource per resource set. |
| `srs_tx_comb_8_rel16` | `tx_comb` | TS 38.211 §6.4.1.4.3 (Rel-16 transmissionComb = n8) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1603` | OCUDU CLI11 restricts tx_comb to {2, 4}; Rel-16 comb size n8 is not supported. |
| `srs_aperiodic_prohibit_lt_20ms` | `periodicity` | TS 38.214 §6.2.1 (rapid aperiodic SRS triggering faster than 20 ms) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:1167-1170` | OCUDU enforces a minimum prohibit time of 20 ms for aperiodic SRS. |
| `srs_30khz_period_2560ms` | `periodicity` | TS 38.331 SRS-PeriodicityAndOffset (2560 ms / sl5120 at 30 kHz) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:1162-1165` | OCUDU caps 30 kHz SCS SRS periodicity at 1280 ms (2560 slots), rejecting 2560 ms. |
| `srs_custom_alpha_tpc_and_spatial_relation` | `power_control` | TS 38.213 §7.3.1 / TS 38.331 (SRS alpha, srs-PowerControlAdjustmentStates, spatialRelationInfo) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1553-1624` | OCUDU only exposes p0; fractional pathloss alpha, separate SRS TPC state, and spatialRelationInfo are not configurable. |
| `srs_explicit_comb_offset_and_cyclic_shift` | `tx_comb` | TS 38.211 §6.4.1.4.2 (explicit combOffset-n2/n4 and cyclicShift-n2/n4 per UE) | `lib/scheduler/config/serving_cell_config_factory.cpp:98-99` | OCUDU assigns tx_comb_offset=0 and tx_comb_cyclic_shift=0 for the first UE and only exposes indirect reuse factors. |
| `srs_custom_aperiodic_slot_offset_and_trigger` | `resource_type` | TS 38.331 SRS-ResourceSet (custom aperiodicSRS-ResourceTrigger 1..3 & slotOffset 1..32) | `lib/scheduler/config/serving_cell_config_factory.cpp:122,139` | OCUDU hardcodes aperiodic_srs_res_trigger = 1 and slot_offset = 7 (validator enforces trigger == set_id + 1 and slot_offset > min_k1). |
