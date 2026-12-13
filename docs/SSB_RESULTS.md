# SSB Conformance Suite Report

## Runnable SSB Test Cases

| case | dimension | cell | k_SSB / offset | state | detail |
|---|---|---|---|---|---|
| `ssb_case_c_baseline` | `pattern_case` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 15.9ms, iperf3 UL 14.33 / DL 36.17 Mbps |
| `ssb_period_5ms` | `periodicity` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 20.9ms, iperf3 UL 16.05 / DL 36.70 Mbps |
| `ssb_period_20ms` | `periodicity` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 17.2ms, iperf3 UL 15.51 / DL 40.87 Mbps |
| `ssb_case_a_15khz` | `pattern_case` | n3 20M/15k 1T1R | 6/5 | **PASS** | ping 3/3 15.2ms, iperf3 UL 18.05 / DL 51.37 Mbps |
| `ssb_case_a_odd_kssb` | `k_ssb` | n41 20M/15k 1T1R | 11/4 | **PASS** | ping 3/3 28.3ms, iperf3 UL 19.33 / DL 44.55 Mbps |
| `ssb_case_b_30khz` | `pattern_case` | n5 20M/30k 1T1R | 22/0 | **PASS** | ping 3/3 14.9ms, iperf3 UL 32.70 / DL 46.13 Mbps |
| `ssb_case_c_below_1p88ghz` | `pattern_case` | n50 20M/30k 1T1R | 18/2 | **PASS** | ping 3/3 21.3ms, iperf3 UL 14.80 / DL 36.69 Mbps |
| `ssb_case_c_1p88_to_2p4ghz` | `pattern_case` | n40 20M/30k 1T1R | 18/2 | **PASS** | ping 3/3 18.7ms, iperf3 UL 15.58 / DL 41.93 Mbps |
| `ssb_case_c_1p88_to_2p4ghz_idx5` | `pattern_case` | n40 20M/30k 1T1R | 18/2 | **PASS** | ping 3/3 13.0ms, iperf3 UL 22.57 / DL 33.54 Mbps |
| `ssb_case_c_2p4_to_3ghz` | `pattern_case` | n41 20M/30k 1T1R | 4/6 | **PASS** | ping 3/3 21.6ms, iperf3 UL 16.26 / DL 43.50 Mbps |
| `ssb_case_d_fr2_120khz` | `pattern_case` | n257 100M/120k 1T1R | 1/20 | **PASS** | ping 3/3 32.8ms, iperf3 UL 20.30 / DL 43.50 Mbps |
| `ssb_kssb_10_low` | `k_ssb` | n78 20M/30k 1T1R | 10/6 | **PASS** | ping 3/3 20.3ms, iperf3 UL 16.29 / DL 39.84 Mbps |
| `ssb_kssb_16_msb` | `k_ssb` | n78 20M/30k 1T1R | 16/6 | **PASS** | ping 3/3 20.4ms, iperf3 UL 15.52 / DL 44.04 Mbps |
| `ssb_kssb_22_max` | `k_ssb` | n78 20M/30k 1T1R | 22/6 | **PASS** | ping 3/3 17.6ms, iperf3 UL 16.43 / DL 42.98 Mbps |
| `ssb_index_1_lmax8` | `ssb_index` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 16.4ms, iperf3 UL 15.64 / DL 39.31 Mbps |
| `ssb_index_7_lmax8` | `ssb_index` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 18.4ms, iperf3 UL 24.02 / DL 35.12 Mbps |
| `ssb_index_3_lmax4` | `ssb_index` | n3 20M/15k 1T1R | 6/5 | **PASS** | ping 3/3 17.5ms, iperf3 UL 37.17 / DL 58.18 Mbps |
| `ssb_multi_2beams` | `multi_ssb` | n78 20M/30k 2T2R | 0/0 | **PASS** | ping 3/3 22.3ms, iperf3 UL 16.58 / DL 53.48 Mbps |
| `ssb_multi_4beams` | `multi_ssb` | n78 20M/30k 4T4R | 0/24 | **PASS** | ping 3/3 39.6ms, iperf3 UL 14.98 / DL 19.39 Mbps |
| `ssb_multi_8beams` | `multi_ssb` | n78 20M/30k 4T4R | 0/24 | **PASS** | ping 3/3 33.5ms, iperf3 UL 15.09 / DL 16.77 Mbps |
| `ssb_pci_0` | `pci` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 15.1ms, iperf3 UL 15.71 / DL 42.97 Mbps |
| `ssb_pci_2` | `pci` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 23.4ms, iperf3 UL 16.10 / DL 37.74 Mbps |
| `ssb_pci_3` | `pci` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 18.5ms, iperf3 UL 16.08 / DL 41.93 Mbps |
| `ssb_pci_1007` | `pci` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 18.7ms, iperf3 UL 15.43 / DL 37.74 Mbps |
| `ssb_dmrs_typea_pos3` | `mib_fields` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 19.5ms, iperf3 UL 15.70 / DL 35.63 Mbps |
| `ssb_coreset0_ss0_offset` | `mib_fields` | n78 20M/30k 1T1R | 0/24 | **PASS** | ping 3/3 21.8ms, iperf3 UL 14.23 / DL 44.55 Mbps |
| `ssb_ss0_nonzero_sym` | `mib_fields` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 17.8ms, iperf3 UL 15.57 / DL 35.11 Mbps |
| `ssb_prach_ro_half` | `prach_ssb` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 15.9ms, iperf3 UL 15.99 / DL 41.40 Mbps |
| `ssb_prach_ro_eighth` | `prach_ssb` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 15.1ms, iperf3 UL 16.44 / DL 37.21 Mbps |
| `ssb_pss_sss_3db_power` | `power` | n78 20M/30k 1T1R | 0/0 | **PASS** | ping 3/3 19.1ms, iperf3 UL 15.49 / DL 42.98 Mbps |
| `ssb_mib_cell_barred` | `mib_fields` | n78 20M/30k 1T1R | 0/0 | **PASS** | UE detected MIB cellBarred and stayed uncamped (no PRACH) |

Totals: PASS 31

## 3GPP SSB Cases OCUDU Cannot Run (13)

| case | dimension | 3GPP reference | OCUDU constraint | reason |
|---|---|---|---|---|
| `ssb_mixed_numerology` | `numerology` | TS 38.211 §7.4.3.1, TS 38.213 §13 (ssb_scs != common_scs) | `du_high_config_validator.cpp:2130-2135, du_cell_config_validation.cpp:350, ssb_mapping.cpp:55` | OCUDU rejects ssb_scs != common_scs (e.g. 15 kHz SSB in 30 kHz carrier, 30 kHz SSB in 15 kHz carrier, 120 kHz SSB in 60 kHz FR2 carrier). |
| `ssb_case_e_240khz` | `pattern_case` | TS 38.213 §4.1 (Case E, 240 kHz SSB SCS, L_max=64) | `du_cell_config_validation.cpp:358-359, ssb_scheduler.cpp:74-76` | OCUDU enforces SSB SCS == 120 kHz for FR2 and has no scheduler handler for Case E (240 kHz). |
| `ssb_period_40_80_160ms` | `periodicity` | TS 38.331 ssb-periodicityServingCell in {ms40, ms80, ms160} | `du_high_config_cli11_schema.cpp:606-608` | OCUDU CLI11 schema restricts cell_cfg.ssb.ssb_period to {5, 10, 20} ms (even though ssb_periodicity enum declares ms40/ms80/ms160). |
| `ssb_odd_kssb_30khz` | `k_ssb` | TS 38.211 §7.4.3.1 (FR1 30 kHz odd k_SSB in {1, 3, ..., 23}) | `du_cell_config_validation.cpp:411, ssb_freq_position_generator.cpp:204-209` | OCUDU PHY requires SSB subcarriers aligned to the 30 kHz CRB grid, enforcing k_SSB % 2 == 0 on 30 kHz. |
| `ssb_no_sib1_gscn_redirect` | `k_ssb` | TS 38.213 §13 (k_SSB in 24..31 FR1 or 12..15 FR2, MIB pdcch-ConfigSIB1 GSCN offset) | `du_cell_config_validation.cpp:394,409, ssb_freq_position_generator.cpp:240-356` | OCUDU caps k_SSB <= 11 (15 kHz) / 23 (30 kHz) and always auto-derives a SIB1-bearing GSCN. |
| `ssb_fr2_index_8_to_63` | `ssb_index` | TS 38.212 §7.1.1 (FR2 L_max=64 ssb_index in 8..63, PBCH payload 3 MSB bits) | `du_cell_config_validation.cpp:364-368` | OCUDU DU cell validation caps every transmitted SSB index strictly below MAX_NOF_SS0_SSB_CANDIDATES (= 8), even on FR2. |
| `ssb_hrf1_only_period_ge_10ms` | `half_frame` | TS 38.213 §4.1 (half-frame bit hrf=1 alone for period >= 10 ms) | `ssb_scheduler.cpp:52-55` | OCUDU schedules SSB bursts starting at slot 0 of each ssb_period (hrf=0); hrf=1 is only emitted alongside hrf=0 when ssb_period == 5 ms. |
| `ssb_coreset0_mux_pattern2_3` | `mib_fields` | TS 38.213 Tables 13-7..13-10 (SSB/CORESET#0 Multiplexing Pattern 2 and Pattern 3) | `pdcch_type0_helpers.cpp:29` | OCUDU scheduler asserts coreset0_param.pattern == mplx_pattern1; Pattern 2 and Pattern 3 are unsupported. |
| `ssb_fr1_ss0_start_sym_ge_2` | `mib_fields` | TS 38.213 Table 13-11 rows 11, 13, 15 (CORESET#0 first symbol = 2 with duration >= 2) | `ssb_freq_position_generator.cpp:131-135, scheduler PDSCH S validation` | OCUDU rejects CORESET#0 configurations whose start_symbol + duration pushes PDSCH start S > 3 (e.g. ss0_index=15 fails with 'Invalid PDSCH S (4 > 3)'). |
| `ssb_prach_nof_ssb_per_ro_gt_1` | `prach_ssb` | TS 38.331 ssb-perRACH-Occasion in {two, four, eight, sixteen} | `du_high_config_cli11_schema.cpp:1866-1879` | OCUDU CLI11 only allows nof_ssb_per_ro in {1/8, 1/4, 1/2, 1}; multiple SSBs sharing one RACH occasion are unsupported. |
| `ssb_multi_ssb_fractional_ro_or_fdm` | `prach_ssb` | TS 38.213 §8.1 (multi-SSB with nof_ssb_per_ro < 1, msg1_fdm > 1, or Other-SI on SS#0) | `du_cell_config_validation.cpp:370-389` | With >1 transmitted SSB, OCUDU requires nof_ssb_per_ro == 1, msg1_fdm == 1, and no SI messages scheduled on SearchSpace#0. |
| `ssb_per_ssb_phy_beamforming` | `beamforming` | TS 38.213 §4.1 (distinct PHY precoding/beam weights per SSB index) | `ssb_configuration.h:168-170` | OCUDU notes 'The beams are not honoured by the PHY yet: every SSB is transmitted on the same beam.' |
| `ssb_nru_shared_spectrum_qcl` | `shared_spectrum` | TS 38.213 §4.1 Rel-16 NR-U (L_max in {10, 20}, ssb-PositionQCL-Relation Q, n46 10 MHz) | `ssb_configuration.h:40, du_high_config_validator.cpp:1661-1664` | OCUDU ssb_bitmap_t only supports L_max in {4, 8, 64} with no NR-U QCL relation, and restricts band n46 to >= 20 MHz. |
