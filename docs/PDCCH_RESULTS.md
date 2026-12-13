# PDCCH Conformance Suite Report

## Runnable PDCCH Test Cases

| case | dimension | cell | state | detail |
|---|---|---|---|---|
| `pdcch_baseline` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.2ms, iperf3 UL 15.53 / DL 36.17 Mbps |
| `pdcch_cs0_24rb_2sym` | `coreset0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.7ms, iperf3 UL 15.66 / DL 39.31 Mbps |
| `pdcch_cs0_24rb_3sym` | `coreset0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.9ms, iperf3 UL 16.47 / DL 34.07 Mbps |
| `pdcch_cs0_48rb_1sym` | `coreset0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.1ms, iperf3 UL 15.99 / DL 46.13 Mbps |
| `pdcch_cs0_48rb_2sym` | `coreset0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.5ms, iperf3 UL 15.68 / DL 43.50 Mbps |
| `pdcch_cs0_max_dur_1` | `coreset0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.5ms, iperf3 UL 15.65 / DL 45.07 Mbps |
| `pdcch_cs0_15khz_24rb_2sym` | `coreset0` | n3 20M/15k 1T1R | **PASS** | ping 3/3 21.1ms, iperf3 UL 34.43 / DL 49.26 Mbps |
| `pdcch_cs0_15khz_48rb_1sym` | `coreset0` | n3 20M/15k 1T1R | **PASS** | ping 3/3 18.4ms, iperf3 UL 33.90 / DL 56.09 Mbps |
| `pdcch_cs0_15khz_96rb_1sym` | `coreset0` | n3 20M/15k 1T1R | **PASS** | ping 3/3 20.6ms, iperf3 UL 36.55 / DL 61.85 Mbps |
| `pdcch_ss0_idx_2` | `searchspace0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.2ms, iperf3 UL 16.58 / DL 41.40 Mbps |
| `pdcch_ss0_idx_4` | `searchspace0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 23.7ms, iperf3 UL 14.43 / DL 36.17 Mbps |
| `pdcch_ss0_idx_8` | `searchspace0` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.6ms, iperf3 UL 15.92 / DL 43.51 Mbps |
| `pdcch_ss0_idx_10_sym1` | `searchspace0` | n78 20M/30k 1T1R | **INCOMPLETE** | the UE did not decode the RAR |
| `pdcch_ss0_15khz_idx_9` | `searchspace0` | n3 20M/15k 1T1R | **PASS** | ping 3/3 12.7ms, iperf3 UL 34.71 / DL 50.31 Mbps |
| `pdcch_ss1_multi_al` | `ss1_css` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.2ms, iperf3 UL 14.58 / DL 35.12 Mbps |
| `pdcch_cs1_narrow_12rb` | `coreset1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.6ms, iperf3 UL 17.29 / DL 44.56 Mbps |
| `pdcch_cs1_mid_24rb_off12` | `coreset1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.9ms, iperf3 UL 15.39 / DL 37.21 Mbps |
| `pdcch_cs1_upper_24rb_off24` | `coreset1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.0ms, iperf3 UL 14.17 / DL 40.88 Mbps |
| `pdcch_cs1_dur_1` | `coreset1` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.9ms, iperf3 UL 15.47 / DL 43.49 Mbps |
| `pdcch_cs1_dur_3` | `coreset1` | n78 20M/30k 1T1R | **INCOMPLETE** | the UE did not receive Registration Accept |
| `pdcch_ss2_al1_only` | `ss2_al` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.0ms, iperf3 UL 15.14 / DL 37.22 Mbps |
| `pdcch_ss2_al2_only` | `ss2_al` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.5ms, iperf3 UL 16.32 / DL 39.84 Mbps |
| `pdcch_ss2_al4_only` | `ss2_al` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.3ms, iperf3 UL 17.65 / DL 41.93 Mbps |
| `pdcch_ss2_al8_only` | `ss2_al` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.6ms, iperf3 UL 16.28 / DL 43.51 Mbps |
| `pdcch_ss2_al16_only` | `ss2_al` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.7ms, iperf3 UL 14.28 / DL 34.07 Mbps |
| `pdcch_ss2_all_als_cqi_neg15` | `ss2_al` | n78 20M/30k 1T1R | **PASS** | ping 3/3 14.3ms, iperf3 UL 16.13 / DL 34.07 Mbps |
| `pdcch_ss2_max_cands_40m` | `ss2_al` | n78 40M/30k 1T1R | **PASS** | ping 3/3 28.8ms, iperf3 UL 23.29 / DL 43.51 Mbps |
| `pdcch_ss2_uss_fallback_00_10` | `dci_format` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.6ms, iperf3 UL 16.24 / DL 33.01 Mbps |
| `pdcch_ss2_css_type3_00_10` | `dci_format` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.2ms, iperf3 UL 14.72 / DL 15.19 Mbps |
| `pdcch_ss2_uss_2x2_mimo` | `dci_format` | n78 20M/30k 2T2R | **PASS** | ping 3/3 23.1ms, iperf3 UL 16.96 / DL 57.13 Mbps |
| `pdcch_ss2_css_15khz_fdd` | `dci_format` | n3 20M/15k 1T1R | **PASS** | ping 3/3 18.8ms, iperf3 UL 32.99 / DL 11.53 Mbps |

Totals: INCOMPLETE 2, PASS 29

## 3GPP PDCCH Cases OCUDU Cannot Run (14)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `pdcch_cs1_interleaved_mapping` | `coreset1` | TS 38.211 §7.3.2.2 (cce-REG-MappingType=interleaved, reg-BundleSize {2,3,6}, interleaverSize {2,3,6}, shiftIndex) | `ran_cell_config_helper.cpp:448-452, du_high_config_cli11_schema.cpp:194-247` | OCUDU hardcodes CORESET#1 to non-interleaved (std::nullopt) and exposes no CLI/YAML option for interleaved CCE-to-REG mapping on CORESET#1. |
| `pdcch_cs1_precoder_all_contiguous` | `coreset1` | TS 38.331 ControlResourceSet precoderGranularity=allContiguousRBs | `ran_cell_config_helper.cpp:452, du_high_config_cli11_schema.cpp:194-247` | OCUDU hardcodes CORESET#1 precoderGranularity to sameAsREG-bundle; allContiguousRBs is not configurable. |
| `pdcch_custom_dmrs_scrambling_id` | `coreset1` | TS 38.211 §7.3.2.3 / §7.4.1.3.1 (pdcch-DMRS-ScramblingID in 0..65535) | `ran_cell_config_helper.cpp:448-452, du_high_config_cli11_schema.cpp:194-247` | OCUDU leaves pdcch-DMRS-ScramblingID unset (always defaults to cell PCI) and exposes no YAML knob. |
| `pdcch_cs1_noncontiguous_bitmap` | `coreset1` | TS 38.331 ControlResourceSet frequencyDomainResources (45-bit arbitrary non-contiguous bitmap) | `du_high_config_translators.cpp:1098-1110` | OCUDU only fills a single contiguous 6-RB block span [coreset1_rb_start .. coreset1_rb_start + coreset1_l_crb). |
| `pdcch_ss_nonzero_monitoring_symbols` | `searchspace_time` | TS 38.331 SearchSpace monitoringSymbolsWithinSlot (start symbol > 0 or multiple occasions/slot) | `ran_cell_config_helper.cpp:458-460, du_cell_config_validation.cpp:102-107` | OCUDU hardcodes monitoringSymbolsWithinSlot to symbol 0 only for SS#1/SS#2 and notes the scheduler only schedules PDCCH from symbol 0. |
| `pdcch_ss_slot_periodicity_offset_duration` | `searchspace_time` | TS 38.331 SearchSpace monitoringSlotPeriodicityAndOffset (sl2..sl2560) and duration > 1 | `ran_cell_config_helper.cpp:465-468, du_high_config_cli11_schema.cpp:170-247` | OCUDU hardcodes SS#1/SS#2 monitoring periodicity=1 slot, offset=0, duration=1 with no YAML options. |
| `pdcch_multiple_dedicated_coresets_and_ss` | `multi_coreset` | TS 38.331 PDCCH-Config (up to 3 CORESETs and 10 SearchSpaces per BWP) | `ran_cell_config_helper.cpp:127-142, du_high_config_cli11_schema.cpp:194-247` | OCUDU builds only a single dedicated CORESET#1 and single dedicated SearchSpace#2 per cell. |
| `pdcch_ss2_on_coreset0_or_common_coreset` | `multi_coreset` | TS 38.331 (SearchSpace#2 linked to CORESET#0; SearchSpace#1 linked to commonControlResourceSet != 0) | `ran_cell_config_helper.cpp:121,462, du_high_config_cli11_schema.cpp:170-247` | OCUDU hardcodes SS#1 to CORESET#0 and SS#2 to CORESET#1; neither CORESET association nor commonControlResourceSet is exposed. |
| `pdcch_dci_format_0_2_and_1_2` | `dci_format` | TS 38.212 §7.3.1.1.3 / §7.3.1.2.3 (Rel-16 compact DCI formats 0_2 and 1_2) | `include/ocudu/ran/pdcch/dci_format.h:14, pdcch_resource_allocator_impl.cpp:172-241` | OCUDU does not implement DCI formats 0_2 or 1_2. |
| `pdcch_group_common_dci_2_x` | `dci_format` | TS 38.212 §7.3.1.3 (group-common DCI formats 2_0 SFI, 2_1 pre-emption, 2_2/2_3 TPC) | `du_cell_config_validation.cpp:181, du_high_config_cli11_schema.cpp:170-247` | OCUDU CSS validation requires f0_0_and_f1_0 and exposes no YAML configuration for DCI 2_0/2_1/2_2/2_3. |
| `pdcch_fr1_15khz_ss0_gt_9` | `searchspace0` | TS 38.213 Table 13-11 rows 10..15 for 15 kHz (and 30 kHz rows 11/13/15 with duration >= 2) | `du_cell_config_validation.cpp:104-107` | OCUDU explicitly rejects ss0_index > 9 on 15 kHz (and ss0_index=15 on 30 kHz with PDSCH S > 3). |
| `pdcch_cross_carrier_and_bwp_switch_dci` | `dci_format` | TS 38.213 §10.1 (CrossCarrierSchedulingConfig CIF field and DCI BWP indicator > 0) | `du_high_config_cli11_schema.cpp:170-247` | OCUDU configures a single initial BWP per cell with no cross-carrier scheduling or multi-BWP switching. |
| `pdcch_tci_state_beam_switching` | `beamforming` | TS 38.331 ControlResourceSet tci-StatesPDCCH-ToAddList / MAC CE TCI state indication | `du_high_config_cli11_schema.cpp:194-247` | OCUDU exposes no PDCCH TCI-State list or dynamic MAC-CE PDCCH beam switching. |
| `pdcch_ss1_rar_non_al4` | `ss1_css` | TS 38.213 §10.1 (CSS SearchSpace#1 RAR/Msg4 at AL1, AL2, AL8, or AL16) | `lib/scheduler/common_scheduling/ra_scheduler.cpp:1377,1454,1692,1804` | OCUDU RA scheduler hardcodes RAR/MsgB DCI aggregation level to AL4; setting ss1_n_candidates[AL4]=0 causes OCUDU to fail transmitting RAR. |
