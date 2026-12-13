# 3GPP PRACH Conformance Test Suite (OCUDU Reference -> OAI nrUE)

This document catalogs the 3GPP NR PRACH & Random Access test matrix driven by [src/prach_suite.py](../src/prach_suite.py), using OCUDU gNB (`34c973a`) as the 3GPP reference standard to exercise OAI nrUE across every PRACH dimension exposed by OCUDU, and explicitly records every 3GPP PRACH feature that OCUDU itself cannot run.

## How to Run

```bash
# List all runnable cases and OCUDU-unsupported cases
make prach-list

# Run the full suite in --core mode (Open5GS 5GC + ping + UL/DL iperf3 + 0 HARQ failures)
make prach-core DURATION=20 PAYLOAD_DURATION=2

# Filter by dimension or case names
make prach-core DIMENSION=long_formats
make prach-core CASES=prach_fdd_fmt1_idx38,prach_tdd_fmtC0_idx172
```

## Pass Standard (`--core` mode)

Every runnable case must achieve:
- NG Setup, RRC Setup, RRC Connected, 5G Registration, PDU Session Established (UE & gNB)
- `oaitun_ue1` interface up, 3/3 ICMP `ping`
- Bi-directional UL & DL `iperf3` payload
- **0 HARQ failures** (no gNB DL NACK / UL CRC KO, no UE DL/UL retransmission)

## Runnable PRACH Test Cases (47)

| # | Case | Dimension | 3GPP Reference | Description |
|---:|---|---|---|---|
| 1 | `prach_baseline` | `baseline` | TS 38.211 Table 6.3.3.2-3 | Baseline n78 20 MHz 30 kHz TDD: short PRACH Format B4 (`idx=159`), root=1, ZCZ=0 |
| 2 | `prach_fdd_fmt0_idx16` | `long_formats` | TS 38.211 Table 6.3.3.2-2 idx=16 | n3 15 kHz FDD long PRACH Format 0 (1.25 kHz, 1 ms) |
| 3 | `prach_fdd_fmt0_idx27` | `long_formats` | TS 38.211 Table 6.3.3.2-2 idx=27 | n3 15 kHz FDD long PRACH Format 0 dense (every subframe) |
| 4 | `prach_fdd_fmt1_idx38` | `long_formats` | TS 38.211 Table 6.3.3.2-2 idx=38 | n3 15 kHz FDD long PRACH Format 1 (1.25 kHz, 2-rep, 3 ms) |
| 5 | `prach_fdd_fmt2_idx55` | `long_formats` | TS 38.211 Table 6.3.3.2-2 idx=55 | n3 15 kHz FDD long PRACH Format 2 (1.25 kHz, 4-rep, 3.5 ms) |
| 6 | `prach_fdd_fmt3_idx72` | `long_formats` | TS 38.211 Table 6.3.3.2-2 idx=72 | n3 15 kHz FDD long PRACH Format 3 (5 kHz, 4-rep) |
| 7 | `prach_tdd_fmt0_idx4` | `long_formats` | TS 38.211 Table 6.3.3.2-3 idx=4 | n78 30 kHz TDD long PRACH Format 0 (1.25 kHz, UL subframe 9) |
| 8 | `prach_tdd_fmt1_ulheavy` | `long_formats` | TS 38.211 Table 6.3.3.2-3 idx=31 | n78 30 kHz UL-heavy TDD long PRACH Format 1 (1.25 kHz, 2-rep) |
| 9 | `prach_tdd_fmt2_ulheavy` | `long_formats` | TS 38.211 Table 6.3.3.2-3 idx=36 | n78 30 kHz UL-heavy TDD long PRACH Format 2 (1.25 kHz, 4-rep) |
| 10 | `prach_tdd_fmt3_idx44` | `long_formats` | TS 38.211 Table 6.3.3.2-3 idx=44 | n78 30 kHz TDD long PRACH Format 3 (5 kHz, 4-rep, UL subframe 9) |
| 11 | `prach_tdd_fmtA1_idx77` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=77 | n78 30 kHz TDD short PRACH Format A1 (S=0, 6 RO/slot) |
| 12 | `prach_tdd_fmtA1_idx81` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=81 | n78 30 kHz TDD short PRACH Format A1 (S=7, 3 RO/slot) |
| 13 | `prach_tdd_fmtA3_idx122` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=122 | n78 30 kHz TDD short PRACH Format A3 (S=0, 2 RO/slot) |
| 14 | `prach_tdd_fmtA3_idx123` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=123 | n78 30 kHz TDD short PRACH Format A3 (S=7, 1 RO/slot, UL subframe 9) |
| 15 | `prach_tdd_fmtB4_idx145` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=145 | n78 30 kHz TDD short PRACH Format B4 sparse 160 ms period (S=0) |
| 16 | `prach_tdd_fmtB4_idx160` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=160 | n78 30 kHz TDD short PRACH Format B4 (S=2, 10 ms period) |
| 17 | `prach_tdd_fmtC0_idx172` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=172 | n78 30 kHz TDD short PRACH Format C0 (1+1 sym, 6 RO/slot) |
| 18 | `prach_tdd_fmtC2_idx196` | `short_formats` | TS 38.211 Table 6.3.3.2-3 idx=196 | n78 30 kHz TDD short PRACH Format C2 (4+2 sym, 2 RO/slot) |
| 19 | `prach_fdd_fmtA1_idx99` | `short_formats` | TS 38.211 Table 6.3.3.2-2 idx=99 | n3 15 kHz FDD short PRACH Format A1 (15 kHz SCS) |
| 20 | `prach_fdd_fmtA3_idx156` | `short_formats` | TS 38.211 Table 6.3.3.2-2 idx=156 | n3 15 kHz FDD short PRACH Format A3 (15 kHz SCS) |
| 21 | `prach_fdd_fmtB4_idx210` | `short_formats` | TS 38.211 Table 6.3.3.2-2 idx=210 | n3 15 kHz FDD short PRACH Format B4 (15 kHz SCS) |
| 22 | `prach_fdd_fmtC0_idx227` | `short_formats` | TS 38.211 Table 6.3.3.2-2 idx=227 | n3 15 kHz FDD short PRACH Format C0 (15 kHz SCS) |
| 23 | `prach_fdd_fmtC2_idx247` | `short_formats` | TS 38.211 Table 6.3.3.2-2 idx=247 | n3 15 kHz FDD short PRACH Format C2 (15 kHz SCS) |
| 24 | `prach_short_root_0` | `root_sequence` | TS 38.211 Table 6.3.3.1-4 | Short PRACH B4 with minimum root sequence index `0` |
| 25 | `prach_short_root_137` | `root_sequence` | TS 38.211 Table 6.3.3.1-4 | Short PRACH B4 with maximum root sequence index `137` (wrap-around) |
| 26 | `prach_long_root_0` | `root_sequence` | TS 38.211 Table 6.3.3.1-3 | Long PRACH Format 0 (FDD) with minimum root sequence index `0` |
| 27 | `prach_long_root_837` | `root_sequence` | TS 38.211 Table 6.3.3.1-3 | Long PRACH Format 0 (FDD) with maximum root sequence index `837` (wrap-around) |
| 28 | `prach_short_zcz_5` | `zero_corr_zone` | TS 38.211 Table 6.3.3.1-7 | Short PRACH B4 with `zeroCorrelationZoneConfig=5` (`N_CS=8`) |
| 29 | `prach_short_zcz_10` | `zero_corr_zone` | TS 38.211 Table 6.3.3.1-7 | Short PRACH B4 with `zeroCorrelationZoneConfig=10` (`N_CS=23`) |
| 30 | `prach_short_zcz_15` | `zero_corr_zone` | TS 38.211 Table 6.3.3.1-7 | Short PRACH B4 with `zeroCorrelationZoneConfig=15` (`N_CS=69`) |
| 31 | `prach_long_zcz_5` | `zero_corr_zone` | TS 38.211 Table 6.3.3.1-5 | Long PRACH Format 0 (FDD) with `zeroCorrelationZoneConfig=5` (`N_CS=26`) |
| 32 | `prach_long_zcz_13` | `zero_corr_zone` | TS 38.211 Table 6.3.3.1-5 | Long PRACH Format 0 (FDD) with `zeroCorrelationZoneConfig=13` (`N_CS=167`) |
| 33 | `prach_freq_start_20` | `freq_domain` | TS 38.211 §6.3.3.2 | Mid-BWP PRACH `prach_frequency_start=20` |
| 34 | `prach_freq_start_24` | `freq_domain` | TS 38.211 §6.3.3.2 | Upper-BWP PRACH `prach_frequency_start=24` (inside PUCCH gap) |
| 35 | `prach_guardband_4` | `freq_domain` | TS 38.211 §6.3.3.2 | Expanded 4-RB guardband on each side of PRACH occasion |
| 36 | `prach_ssb_per_ro_half` | `ssb_and_preambles` | TS 38.213 §8.1 | `nof_ssb_per_ro=1/2` (2 RACH occasions per SSB) |
| 37 | `prach_ssb_per_ro_eighth` | `ssb_and_preambles` | TS 38.213 §8.1 | `nof_ssb_per_ro=1/8` (8 RACH occasions per SSB) |
| 38 | `prach_preambles_16` | `ssb_and_preambles` | TS 38.331 | Reduced preamble pool: `total_nof_ra_preambles=16`, `nof_cb_preambles_per_ssb=16` |
| 39 | `prach_cfra_32cb_64tot` | `ssb_and_preambles` | TS 38.331 | CBRA/CFRA preamble split: 32 CB out of 64 total, `cfra_enabled=true` |
| 40 | `prach_rar_win_8_fdd` | `ra_procedure` | TS 38.321 §5.1.4 | Tight `ra_resp_window=8` slots (8 ms on n3 15 kHz FDD) |
| 41 | `prach_msg3_mcs_5` | `ra_procedure` | TS 38.213 §8.3 | Msg3 scheduled with `fixed_msg3_mcs=5` (QPSK high rate) |
| 42 | `prach_msg3_mcs_10` | `ra_procedure` | TS 38.213 §8.3 | Msg3 scheduled with `fixed_msg3_mcs=10` (16QAM) |
| 43 | `prach_pw_neg110_ramp6` | `ra_procedure` | TS 38.213 §7.4 | `preamble_rx_target_pw=-110` dBm, `power_ramping_step_db=6`, `preamble_trans_max=20` |
| 44 | `prach_pw_neg80_ramp0` | `ra_procedure` | TS 38.213 §7.4 | `preamble_rx_target_pw=-80` dBm, `power_ramping_step_db=0`, `preamble_trans_max=3` |
| 45 | `prach_backoff_ind_20ms` | `ra_procedure` | TS 38.321 §5.1.4 | RAR Backoff Indicator configured (`duration=20 ms`, `max_preambles=8`) |
| 46 | `prach_two_step_tdd_b4` | `two_step_rach` | TS 38.213 §8.1A | Rel-16 2-step RACH (MsgA/MsgB) broadcast in SIB1 on n78 TDD Format B4 |
| 47 | `prach_two_step_fdd_fmt0` | `two_step_rach` | TS 38.213 §8.1A | Rel-16 2-step RACH (MsgA/MsgB) broadcast in SIB1 on n3 FDD Format 0 |

## 3GPP PRACH Cases OCUDU Cannot Run (14)

| # | Case | Dimension | 3GPP Reference | OCUDU Source Constraint | Reason |
|---:|---|---|---|---|---|
| 1 | `prach_format_a2` | `short_formats` | TS 38.211 Tables 6.3.3.2-2/3 | `prach_helper.cpp:20-22` | Excludes FR1 FDD `[108..146]` and FR1 TDD `[87..109]` (all Format A2 indices). |
| 2 | `prach_format_b1` | `short_formats` | TS 38.211 Tables 6.3.3.2-2/3 | `prach_configuration.cpp:190-210,410-421` | All Format B1 entries marked `PRACH_CONFIG_RESERVED`. |
| 3 | `prach_mixed_formats_a1b1_a2b2_a3b3` | `short_formats` | TS 38.211 Tables 6.3.3.2-2/3 | `prach_configuration.cpp:121-189,488-532` | All mixed `A1/B1`, `A2/B2`, `A3/B3` entries marked `PRACH_CONFIG_RESERVED`. |
| 4 | `prach_fr2_non_b4_formats` | `fr2_formats` | TS 38.211 Table 6.3.3.2-4 | `prach_helper.cpp:24` | Restricts FR2 indices to `[112..143]` only; excludes FR2 A1/A2/A3/B1/C2/mixed. |
| 5 | `prach_restricted_sets_type_a_and_b` | `restricted_sets` | TS 38.211 §6.3.3.1 | `ran_cell_config_helper.cpp:231` | Hardcodes `restricted_set = UNRESTRICTED`; no Type A or Type B restricted sets. |
| 6 | `prach_msg1_fdm_gt_1` | `freq_domain` | TS 38.213 §8.1 | `ran_cell_config_helper.cpp:238` | Hardcodes `msg1_fdm = 1`; no `msg1-FDM` in `{2, 4, 8}`. |
| 7 | `prach_ssb_per_ro_gt_1` | `ssb_and_preambles` | TS 38.213 §8.1 | `du_high_config_cli11_schema.cpp:1864-1879` | CLI11 only allows `{1/8, 1/4, 1/2, 1}`; no `{2, 4, 8, 16}` SSBs per RO. |
| 8 | `prach_special_slot_tdd` | `tdd_timing` | TS 38.213 §8.1 | `prach_helper.cpp:91-92` | Requires full UL slots (`is_tdd_full_ul_slot`); no PRACH in TDD special slots. |
| 9 | `prach_independent_msg1_scs` | `subcarrier_spacing` | TS 38.331 | `du_high_config_translators.cpp:947` | Derives short-PRACH `msg1_scs` from `common_scs`; no independent PRACH SCS. |
| 10 | `prach_detector_uncalibrated_zcz` | `zero_corr_zone` | TS 38.211 Tables 6.3.3.1-5/7 | `prach_detector_phy_validator_impl.cpp:35` | Rejects specific valid 1-port `(format, ZCZ)` pairs (e.g., B4 `ZCZ=1,2`, F0 `ZCZ=15`). |
| 11 | `prach_rar_window_gt_10ms_nru` | `ra_procedure` | TS 38.331 | `du_high_config_validator.cpp:2297-2302` | Enforces `ra_resp_window <= 10 ms` in licensed bands (no NR-U `sl40`/`sl80`). |
| 12 | `prach_group_b_and_con_res_timer_knobs` | `ra_procedure` | TS 38.331 | `du_high_config_cli11_schema.cpp:1764-1910` | No YAML knobs for Group B preambles, `rsrp-ThresholdSSB`, or `ra-ContentionResolutionTimer`. |
| 13 | `prach_rar_window_lt_pipeline_delay` | `ra_procedure` | TS 38.321 §5.1.4 | `ra_scheduler.cpp` (ZMQ pipeline ~7 slots) | In OCUDU ZMQ mode at 30 kHz TDD, PRACH reaches the scheduler ~7 slots later (`slot_tx=145.6` for `prach_slot=144.19`), leaving no valid RAR+Msg3 slot inside `ra_resp_window <= 10`. |
| 14 | `prach_two_step_time_mux_occasions` | `two_step_rach` | TS 38.213 §8.1A | `du_cell_config_validation.cpp:759` | Rejects 2-step RACH when `nof_occasions_within_slot > 1`. |

## Live Run Results

See [PRACH_RESULTS.md](PRACH_RESULTS.md) and [prach_verdicts.json](prach_verdicts.json) for the live `--core` results against OAI nrUE.
