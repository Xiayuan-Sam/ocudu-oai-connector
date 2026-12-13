# PRACH Conformance Suite Report

## Runnable PRACH Test Cases

| case | dimension | cell | state | detail |
|---|---|---|---|---|
| `prach_baseline` | `baseline` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.5ms, iperf3 UL 14.59 / DL 36.16 Mbps |
| `prach_fdd_fmt0_idx16` | `long_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 15.5ms, iperf3 UL 34.43 / DL 57.64 Mbps |
| `prach_fdd_fmt0_idx27` | `long_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 22.6ms, iperf3 UL 19.04 / DL 26.21 Mbps |
| `prach_fdd_fmt1_idx38` | `long_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 14.9ms, iperf3 UL 37.73 / DL 56.08 Mbps |
| `prach_fdd_fmt2_idx55` | `long_formats` | n3 20M/15k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=39) |
| `prach_fdd_fmt3_idx72` | `long_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 21.8ms, iperf3 UL 34.95 / DL 54.51 Mbps |
| `prach_tdd_fmt0_idx4` | `long_formats` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=1) |
| `prach_tdd_fmt1_ulheavy` | `long_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.1ms, iperf3 UL 22.36 / DL 34.60 Mbps |
| `prach_tdd_fmt2_ulheavy` | `long_formats` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=73, discards=11) |
| `prach_tdd_fmt3_idx44` | `long_formats` | n78 20M/30k 1T1R | **INCOMPLETE** | HARQ failures detected (PUSCH crc=KO=2) |
| `prach_tdd_fmtA1_idx77` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.1ms, iperf3 UL 13.41 / DL 36.69 Mbps |
| `prach_tdd_fmtA1_idx81` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.5ms, iperf3 UL 12.97 / DL 35.65 Mbps |
| `prach_tdd_fmtA3_idx122` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.6ms, iperf3 UL 13.89 / DL 39.83 Mbps |
| `prach_tdd_fmtA3_idx123` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.7ms, iperf3 UL 15.73 / DL 37.21 Mbps |
| `prach_tdd_fmtB4_idx145` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.8ms, iperf3 UL 17.30 / DL 43.50 Mbps |
| `prach_tdd_fmtB4_idx160` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.5ms, iperf3 UL 16.38 / DL 39.84 Mbps |
| `prach_tdd_fmtC0_idx172` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.5ms, iperf3 UL 15.24 / DL 38.79 Mbps |
| `prach_tdd_fmtC2_idx196` | `short_formats` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.9ms, iperf3 UL 15.20 / DL 39.83 Mbps |
| `prach_fdd_fmtA1_idx99` | `short_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 21.1ms, iperf3 UL 31.13 / DL 44.56 Mbps |
| `prach_fdd_fmtA3_idx156` | `short_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 17.4ms, iperf3 UL 36.20 / DL 56.61 Mbps |
| `prach_fdd_fmtB4_idx210` | `short_formats` | n3 20M/15k 1T1R | **INCOMPLETE** | the gNB did not detect a PRACH |
| `prach_fdd_fmtC0_idx227` | `short_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 14.5ms, iperf3 UL 30.05 / DL 53.47 Mbps |
| `prach_fdd_fmtC2_idx247` | `short_formats` | n3 20M/15k 1T1R | **PASS** | ping 3/3 17.2ms, iperf3 UL 32.20 / DL 53.46 Mbps |
| `prach_short_root_0` | `root_sequence` | n78 20M/30k 1T1R | **PASS** | ping 3/3 15.6ms, iperf3 UL 15.78 / DL 39.84 Mbps |
| `prach_short_root_137` | `root_sequence` | n78 20M/30k 1T1R | **PASS** | ping 3/3 20.5ms, iperf3 UL 15.61 / DL 40.35 Mbps |
| `prach_long_root_0` | `root_sequence` | n3 20M/15k 1T1R | **PASS** | ping 3/3 15.8ms, iperf3 UL 34.35 / DL 47.70 Mbps |
| `prach_long_root_837` | `root_sequence` | n3 20M/15k 1T1R | **PASS** | ping 3/3 15.3ms, iperf3 UL 32.21 / DL 58.19 Mbps |
| `prach_short_zcz_5` | `zero_corr_zone` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.3ms, iperf3 UL 15.54 / DL 36.69 Mbps |
| `prach_short_zcz_10` | `zero_corr_zone` | n78 20M/30k 1T1R | **PASS** | ping 3/3 18.0ms, iperf3 UL 15.38 / DL 41.41 Mbps |
| `prach_short_zcz_15` | `zero_corr_zone` | n78 20M/30k 1T1R | **PASS** | ping 3/3 13.8ms, iperf3 UL 15.94 / DL 40.36 Mbps |
| `prach_long_zcz_5` | `zero_corr_zone` | n3 20M/15k 1T1R | **PASS** | ping 3/3 12.9ms, iperf3 UL 34.29 / DL 59.22 Mbps |
| `prach_long_zcz_13` | `zero_corr_zone` | n3 20M/15k 1T1R | **PASS** | ping 3/3 20.2ms, iperf3 UL 38.58 / DL 57.13 Mbps |
| `prach_freq_start_20` | `freq_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.9ms, iperf3 UL 15.41 / DL 37.21 Mbps |
| `prach_freq_start_24` | `freq_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.2ms, iperf3 UL 15.27 / DL 40.36 Mbps |
| `prach_guardband_4` | `freq_domain` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.2ms, iperf3 UL 16.09 / DL 38.78 Mbps |
| `prach_ssb_per_ro_half` | `ssb_and_preambles` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.6ms, iperf3 UL 14.40 / DL 42.46 Mbps |
| `prach_ssb_per_ro_eighth` | `ssb_and_preambles` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.9ms, iperf3 UL 15.92 / DL 42.98 Mbps |
| `prach_preambles_16` | `ssb_and_preambles` | n78 20M/30k 1T1R | **PASS** | ping 3/3 17.0ms, iperf3 UL 16.43 / DL 39.83 Mbps |
| `prach_cfra_32cb_64tot` | `ssb_and_preambles` | n78 20M/30k 1T1R | **PASS** | ping 3/3 22.5ms, iperf3 UL 16.46 / DL 41.40 Mbps |
| `prach_rar_win_8_fdd` | `ra_procedure` | n3 20M/15k 1T1R | **PASS** | ping 3/3 18.2ms, iperf3 UL 33.98 / DL 52.95 Mbps |
| `prach_msg3_mcs_5` | `ra_procedure` | n78 20M/30k 1T1R | **PASS** | ping 3/3 19.0ms, iperf3 UL 15.00 / DL 42.99 Mbps |
| `prach_msg3_mcs_10` | `ra_procedure` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.9ms, iperf3 UL 15.93 / DL 37.74 Mbps |
| `prach_pw_neg110_ramp6` | `ra_procedure` | n78 20M/30k 1T1R | **PASS** | ping 3/3 21.1ms, iperf3 UL 15.55 / DL 44.56 Mbps |
| `prach_pw_neg80_ramp0` | `ra_procedure` | n78 20M/30k 1T1R | **PASS** | ping 3/3 24.9ms, iperf3 UL 15.18 / DL 39.84 Mbps |
| `prach_backoff_ind_20ms` | `ra_procedure` | n78 20M/30k 1T1R | **PASS** | ping 3/3 16.9ms, iperf3 UL 15.74 / DL 38.26 Mbps |
| `prach_two_step_tdd_b4` | `two_step_rach` | n78 20M/30k 1T1R | **FAIL** | nrUE aborted: In config_preamble_index() /home/jinshang/Codes/ocudu_oai_connector/build/oai-src/openair2/LAYER2/NR_MAC_UE/nr_ra_procedures.c:219 Share |
| `prach_two_step_fdd_fmt0` | `two_step_rach` | n3 20M/15k 1T1R | **FAIL** | nrUE aborted: In config_preamble_index() /home/jinshang/Codes/ocudu_oai_connector/build/oai-src/openair2/LAYER2/NR_MAC_UE/nr_ra_procedures.c:219 Share |

Totals: FAIL 2, INCOMPLETE 5, PASS 40

## 3GPP PRACH Cases OCUDU Cannot Run (14)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `prach_format_a2` | `short_formats` | TS 38.211 Tables 6.3.3.2-2/3 (PRACH Format A2, 4 symbols) | `lib/ran/prach/prach_helper.cpp:20-22` | OCUDU prach_config_index_is_valid() explicitly excludes FR1 FDD [108..146] and FR1 TDD [87..109], rejecting all Format A2 indices. |
| `prach_format_b1` | `short_formats` | TS 38.211 Tables 6.3.3.2-2/3 (PRACH Format B1, 2 symbols with extended GP) | `lib/ran/prach/prach_configuration.cpp:190-210,410-421` | OCUDU marks every Format B1 table entry as PRACH_CONFIG_RESERVED (invalid) and excludes them in prach_helper.cpp:20-22. |
| `prach_mixed_formats_a1b1_a2b2_a3b3` | `short_formats` | TS 38.211 Tables 6.3.3.2-2/3 (mixed PRACH Formats A1/B1, A2/B2, A3/B3) | `lib/ran/prach/prach_configuration.cpp:121-129,150-159,180-189,488-532` | OCUDU marks all A1/B1, A2/B2, and A3/B3 entries as PRACH_CONFIG_RESERVED (invalid). |
| `prach_fr2_non_b4_formats` | `fr2_formats` | TS 38.211 Table 6.3.3.2-4 (FR2 Formats A1, A2, A3, B1, C2, A1/B1, A2/B2, A3/B3) | `lib/ran/prach/prach_helper.cpp:24` | OCUDU restricts FR2 PRACH configuration indices to [112..143] only, rejecting FR2 Formats A1, A2, A3, B1, C2, and mixed formats. |
| `prach_restricted_sets_type_a_and_b` | `restricted_sets` | TS 38.211 §6.3.3.1 (restrictedSetConfig = restrictedSetTypeA / restrictedSetTypeB) | `lib/scheduler/config/ran_cell_config_helper.cpp:231` | OCUDU hardcodes restricted_set = UNRESTRICTED and does not expose restrictedSetTypeA or restrictedSetTypeB for high-speed cells. |
| `prach_msg1_fdm_gt_1` | `freq_domain` | TS 38.213 §8.1 (msg1-FDM in {2, 4, 8} frequency-multiplexed RACH occasions) | `lib/scheduler/config/ran_cell_config_helper.cpp:238` | OCUDU hardcodes msg1_fdm = 1 and exposes no YAML option for msg1-FDM = 2, 4, or 8. |
| `prach_ssb_per_ro_gt_1` | `ssb_and_preambles` | TS 38.213 §8.1 (ssb-perRACH-Occasion in {2, 4, 8, 16} multiple SSBs per RO) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1864-1879` | OCUDU CLI11 only allows nof_ssb_per_ro in {1/8, 1/4, 1/2, 1}; sharing one RACH occasion across 2, 4, 8, or 16 SSBs is not configurable. |
| `prach_special_slot_tdd` | `tdd_timing` | TS 38.213 §8.1 (short PRACH occasions inside TDD flexible/special slot UL symbols) | `lib/ran/prach/prach_helper.cpp:91-92` | OCUDU requires every PRACH slot to be a full UL slot (is_tdd_full_ul_slot) and explicitly disallows PRACH in TDD special slots. |
| `prach_independent_msg1_scs` | `subcarrier_spacing` | TS 38.331 RACH-ConfigCommon (msg1-SubcarrierSpacing != initial UL BWP SCS) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_translators.cpp:947` | OCUDU derives short-PRACH msg1_scs directly from base_cell.common_scs; independent PRACH SCS (e.g. 15 kHz PRACH in 30 kHz UL BWP) is not configurable. |
| `prach_detector_uncalibrated_zcz` | `zero_corr_zone` | TS 38.211 Tables 6.3.3.1-5/7 (all valid ZCZ 0..15 for 1-port PRACH detector) | `lib/phy/upper/channel_processors/prach/prach_detector_phy_validator_impl.cpp:35` | OCUDU's PRACH PHY detector validator rejects specific valid 3GPP 1-port (format, ZCZ) pairs such as Format B4 ZCZ=1,2 and Format 0 ZCZ=15. |
| `prach_rar_window_gt_10ms_nru` | `ra_procedure` | TS 38.331 RACH-ConfigGeneric (ra-ResponseWindow > 10 ms, e.g. sl40/sl80 for NR-U) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_validator.cpp:2297-2302` | OCUDU enforces ra_resp_window <= 10 ms in licensed bands, rejecting sl40/sl80 at 30 kHz SCS. |
| `prach_group_b_and_con_res_timer_knobs` | `ra_procedure` | TS 38.331 RACH-ConfigCommon (groupBconfigured, rsrp-ThresholdSSB, ra-ContentionResolutionTimer) | `apps/units/flexible_o_du/o_du_high/du_high/du_high_config_cli11_schema.cpp:1764-1910` | OCUDU does not expose YAML knobs for Msg3 Group B preamble partitioning, rsrp-ThresholdSSB, or custom ra-ContentionResolutionTimer values. |
| `prach_rar_window_lt_pipeline_delay` | `ra_procedure` | TS 38.321 §5.1.4 (ultra-short ra-ResponseWindow = sl1, sl2, sl4, sl8, sl10 at 30 kHz TDD) | `lib/scheduler/common_scheduling/ra_scheduler.cpp (ZMQ pipeline latency ~7 slots)` | In OCUDU ZMQ mode at 30 kHz TDD (7D1S2U), PRACH arrives at the scheduler ~7 slots later (slot_tx=145.6 for prach_slot=144.19), leaving no valid RAR+Msg3 slot inside ra_resp_window <= 10. |
| `prach_two_step_time_mux_occasions` | `two_step_rach` | TS 38.213 §8.1A (2-step RACH MsgA with multiple time-multiplexed ROs per slot) | `lib/du/du_cell_config_validation.cpp:759` | OCUDU explicitly rejects 2-step RACH whenever prach_cfg.nof_occasions_within_slot > 1. |
