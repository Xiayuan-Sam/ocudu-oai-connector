# 3GPP PDCCH Conformance Test Plan (OCUDU Reference vs. OAI nrUE)

This document lists all 3GPP Physical Downlink Control Channel (PDCCH) test cases in [`src/pdcch_suite.py`](../src/pdcch_suite.py) and records every 3GPP PDCCH configuration that the pinned OCUDU gNB snapshot (`34c973a`) cannot run.

## Pass Standard

- In default (no-core) mode: `RRC setup` + `RRC connected` + **`0 HARQ failures`**.
- In `--core` mode (`make pdcch-core`): `NG setup` + `RRC setup` + `RRC connected` + `registration` + `PDU session (UE & gNB)` + `oaitun_ue1` + 3/3 ICMP `ping` + bi-directional UL & DL `iperf3` + **`0 HARQ failures`**.

## Runnable PDCCH Test Cases (31)

| # | Case | Dimension | 3GPP Spec Reference | OCUDU Cell Config |
|---:|---|---|---|---|
| 1 | `pdcch_baseline` | `baseline` | TS 38.213 §10.1/§13 | `n78` 20 MHz 30 kHz default CORESET#0/1, SS#0/1/2, USS DCI `0_1`/`1_1` |
| 2 | `pdcch_cs0_24rb_2sym` | `coreset0` | TS 38.213 Table 13-4 idx 0 | `n78`, `coreset0_index=0` (24 RBs, 2 sym = 8 CCEs, offset 0) |
| 3 | `pdcch_cs0_24rb_3sym` | `coreset0` | TS 38.213 Table 13-4 idx 5 | `n78`, `coreset0_index=5` (24 RBs, 3 sym = 12 CCEs, `pos3`) |
| 4 | `pdcch_cs0_48rb_1sym` | `coreset0` | TS 38.213 Table 13-4 idx 10 | `n78`, `coreset0_index=10` (48 RBs, 1 sym = 8 CCEs, offset 12) |
| 5 | `pdcch_cs0_48rb_2sym` | `coreset0` | TS 38.213 Table 13-4 idx 13 | `n78`, `coreset0_index=13` (48 RBs, 2 sym = 16 CCEs) |
| 6 | `pdcch_cs0_max_dur_1` | `coreset0` | TS 38.213 Table 13-4 | `n78`, `max_coreset0_duration=1` |
| 7 | `pdcch_cs0_15khz_24rb_2sym` | `coreset0` | TS 38.213 Table 13-1 idx 0 | `n3` 15 kHz, `coreset0_index=0` (24 RBs, 2 sym = 8 CCEs) |
| 8 | `pdcch_cs0_15khz_48rb_1sym` | `coreset0` | TS 38.213 Table 13-1 idx 6 | `n3` 15 kHz, `coreset0_index=6` (48 RBs, 1 sym = 8 CCEs) |
| 9 | `pdcch_cs0_15khz_96rb_1sym` | `coreset0` | TS 38.213 Table 13-1 idx 12 | `n3` 15 kHz, `coreset0_index=12` (96 RBs, 1 sym = 16 CCEs) |
| 10 | `pdcch_ss0_idx_2` | `searchspace0` | TS 38.213 Table 13-11 row 2 | `n78`, `ss0_index=2` (`O=2, M=1`, sym 0) |
| 11 | `pdcch_ss0_idx_4` | `searchspace0` | TS 38.213 Table 13-11 row 4 | `n78`, `ss0_index=4` (`O=5, M=1`, sym 0) |
| 12 | `pdcch_ss0_idx_8` | `searchspace0` | TS 38.213 Table 13-11 row 8 | `n78`, `ss0_index=8` (`O=0, M=2`, sym 0) |
| 13 | `pdcch_ss0_idx_10_sym1` | `searchspace0` | TS 38.213 Table 13-11 row 10 | `n78`, `ss0_index=10` (`O=0, M=1`, **start symbol 1**) |
| 14 | `pdcch_ss0_15khz_idx_9` | `searchspace0` | TS 38.213 Table 13-11 row 9 | `n3` 15 kHz, `ss0_index=9` (`O=5, M=2`) |
| 15 | `pdcch_ss1_multi_al` | `ss1_css` | TS 38.213 §10.1 (CSS mixed AL) | `n78`, `coreset0_index=13`, `ss1_n_candidates=[0,2,2,2,1]` |
| 20 | `pdcch_cs1_narrow_12rb` | `coreset1` | TS 38.211 §7.3.2.2 (4 CCEs) | `n78`, `coreset1_l_crb=12`, `coreset1_duration=2` |
| 21 | `pdcch_cs1_mid_24rb_off12` | `coreset1` | TS 38.211 §7.3.2.2 (`rb_start=12`) | `n78`, `coreset1_rb_start=12`, `coreset1_l_crb=24` |
| 22 | `pdcch_cs1_upper_24rb_off24` | `coreset1` | TS 38.211 §7.3.2.2 (`rb_start=24`) | `n78`, `coreset1_rb_start=24`, `coreset1_l_crb=24` |
| 23 | `pdcch_cs1_dur_1` | `coreset1` | TS 38.211 §7.3.2.2 (1 sym) | `n78`, `coreset1_duration=1` |
| 24 | `pdcch_cs1_dur_3` | `coreset1` | TS 38.211 §7.3.2.2 (3 sym, `pos3`) | `n78`, `coreset1_duration=3` |
| 25 | `pdcch_ss2_al1_only` | `ss2_al` | TS 38.213 §10.1 (USS AL1) | `n78`, `ss2_n_candidates=[8,0,0,0,0]` |
| 26 | `pdcch_ss2_al2_only` | `ss2_al` | TS 38.213 §10.1 (USS AL2) | `n78`, `ss2_n_candidates=[0,4,0,0,0]` |
| 27 | `pdcch_ss2_al4_only` | `ss2_al` | TS 38.213 §10.1 (USS AL4) | `n78`, `ss2_n_candidates=[0,0,4,0,0]` |
| 28 | `pdcch_ss2_al8_only` | `ss2_al` | TS 38.213 §10.1 (USS AL8) | `n78`, `coreset1_duration=2`, `ss2_n_candidates=[0,0,0,2,0]` |
| 29 | `pdcch_ss2_al16_only` | `ss2_al` | TS 38.213 §10.1 (USS AL16) | `n78`, `coreset1_duration=2`, `ss2_n_candidates=[0,0,0,0,1]` |
| 30 | `pdcch_ss2_all_als_cqi_neg15` | `ss2_al` | TS 38.213 §10.1 (all 5 ALs) | `n78`, `coreset1_duration=2`, `ss2_n_candidates=[2,2,2,2,1]`, `al_cqi_offset=-15` |
| 31 | `pdcch_ss2_max_cands_40m` | `ss2_al` | TS 38.213 Table 10.1-2 (32/36 cands) | `n78` 40 MHz, `coreset1_duration=2`, `ss2_n_candidates=[4,4,4,2,1]` |
| 32 | `pdcch_ss2_uss_fallback_00_10` | `dci_format` | TS 38.212 §7.3.1 (USS `0_0`/`1_0`) | `n78` 64QAM, `dci_format_0_1_and_1_1=false` |
| 33 | `pdcch_ss2_css_type3_00_10` | `dci_format` | TS 38.213 §10.1 (Type3-CSS `0_0`/`1_0`) | `n78` 64QAM, `ss2_type="common"`, `dci_format_0_1_and_1_1=false` |
| 34 | `pdcch_ss2_uss_2x2_mimo` | `dci_format` | TS 38.212 §7.3.1 (2T2R MIMO `0_1`/`1_1`) | `n78` 2T2R, USS DCI `0_1`/`1_1` |
| 35 | `pdcch_ss2_css_15khz_fdd` | `dci_format` | TS 38.213 §10.1 (15 kHz Type3-CSS) | `n3` 15 kHz FDD 64QAM, `ss2_type="common"`, `dci_format_0_1_and_1_1=false` |

## 3GPP PDCCH Cases OCUDU Cannot Run (14)

| # | Case | Dimension | 3GPP Reference | OCUDU Source Reference | Reason OCUDU Cannot Run |
|---:|---|---|---|---|---|
| 1 | `pdcch_cs1_interleaved_mapping` | `coreset1` | TS 38.211 §7.3.2.2 (`interleaved`, `L/R/shiftIndex`) | `ran_cell_config_helper.cpp:448-452` | CORESET#1 is hardcoded non-interleaved (`std::nullopt`); no YAML option. |
| 2 | `pdcch_cs1_precoder_all_contiguous` | `coreset1` | TS 38.331 `precoderGranularity=allContiguousRBs` | `ran_cell_config_helper.cpp:452` | Hardcoded `same_as_reg_bundle`; not configurable in YAML. |
| 3 | `pdcch_custom_dmrs_scrambling_id` | `coreset1` | TS 38.211 §7.3.2.3 (`pdcch-DMRS-ScramblingID`) | `ran_cell_config_helper.cpp:448-452` | Always unset (defaults to cell PCI); no YAML option. |
| 4 | `pdcch_cs1_noncontiguous_bitmap` | `coreset1` | TS 38.331 `frequencyDomainResources` (45-bit non-contiguous) | `du_high_config_translators.cpp:1098-1110` | Only fills a single contiguous 6-RB span. |
| 5 | `pdcch_ss_nonzero_monitoring_symbols` | `searchspace_time` | TS 38.331 `monitoringSymbolsWithinSlot` (> sym 0 / multi) | `ran_cell_config_helper.cpp:458-460`, `du_cell_config_validation.cpp:102-107` | Hardcoded to symbol 0 only for SS#1/SS#2. |
| 6 | `pdcch_ss_slot_periodicity_offset_duration` | `searchspace_time` | TS 38.331 `monitoringSlotPeriodicityAndOffset` / `duration > 1` | `ran_cell_config_helper.cpp:465-468` | Hardcoded periodicity=1 slot, offset=0, duration=1. |
| 7 | `pdcch_multiple_dedicated_coresets_and_ss` | `multi_coreset` | TS 38.331 (up to 3 CORESETs, 10 SearchSpaces/BWP) | `ran_cell_config_helper.cpp:127-142` | Only 1 dedicated CORESET#1 and 1 dedicated SS#2 are created. |
| 8 | `pdcch_ss2_on_coreset0_or_common_coreset` | `multi_coreset` | TS 38.331 (SS#2 on CORESET#0; SS#1 on common CORESET != 0) | `ran_cell_config_helper.cpp:121,462` | Hardcoded SS#1->CORESET#0 and SS#2->CORESET#1. |
| 9 | `pdcch_dci_format_0_2_and_1_2` | `dci_format` | TS 38.212 §7.3.1 (Rel-16 compact DCI `0_2`/`1_2`) | `include/ocudu/ran/pdcch/dci_format.h:14` | Not implemented in OCUDU. |
| 10 | `pdcch_group_common_dci_2_x` | `dci_format` | TS 38.212 §7.3.1.3 (DCI `2_0`/`2_1`/`2_2`/`2_3`) | `du_cell_config_validation.cpp:181` | Not configurable in YAML; CSS requires `f0_0_and_f1_0`. |
| 11 | `pdcch_fr1_15khz_ss0_gt_9` | `searchspace0` | TS 38.213 Table 13-11 rows 10..15 (15 kHz) | `du_cell_config_validation.cpp:104-107` | Explicitly rejected (`ss0_index <= 9` enforced for 15 kHz). |
| 12 | `pdcch_cross_carrier_and_bwp_switch_dci` | `dci_format` | TS 38.213 §10.1 (CIF / multi-BWP indicator) | `du_high_config_cli11_schema.cpp:170-247` | Single initial BWP per cell, no cross-carrier scheduling. |
| 13 | `pdcch_tci_state_beam_switching` | `beamforming` | TS 38.331 `tci-StatesPDCCH-ToAddList` / MAC-CE TCI | `du_high_config_cli11_schema.cpp:194-247` | Not exposed in YAML. |
| 14 | `pdcch_ss1_rar_non_al4` | `ss1_css` | TS 38.213 §10.1 (CSS RAR/Msg4 at AL1/2/8/16) | `ra_scheduler.cpp:1377,1454,1692,1804` | OCUDU RA scheduler hardcodes RAR/MsgB DCI aggregation level to `AL4`; disabling AL4 in SS#1 prevents RAR TX. |

## Latest Results

See [`docs/PDCCH_RESULTS.md`](PDCCH_RESULTS.md) (Markdown summary) and [`docs/pdcch_verdicts.json`](pdcch_verdicts.json) (structured verdicts) for the recorded `--core` run against OAI nrUE (`29 PASS`, `2 INCOMPLETE`, `0 FAIL`, `14 OCUDU-unsupported`).

## Usage

```bash
make pdcch-list
make pdcch-core
make pdcch-core DIMENSION=ss2_al
make pdcch-core CASES=pdcch_ss2_al1_only,pdcch_ss2_al16_only
```
