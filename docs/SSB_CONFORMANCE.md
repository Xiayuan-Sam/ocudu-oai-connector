# 3GPP SSB Conformance Test Plan (OCUDU Reference vs. OAI nrUE)

This document lists all 3GPP Synchronization Signal Block (SSB) test cases in [`src/ssb_suite.py`](../src/ssb_suite.py) and records every 3GPP SSB configuration that the pinned OCUDU gNB snapshot (`34c973a`) cannot run.

## Pass Standard

- **Attach cases (`expect = attach`)**:
  - In default (no-core) mode: `RRC setup` + `RRC connected` + **`0 HARQ failures`**.
  - In `--core` mode (`make ssb-core`): `NG setup` + `RRC setup` + `RRC connected` + `registration` + `PDU session (UE & gNB)` + `oaitun_ue1` + 3/3 ICMP `ping` + bi-directional UL & DL `iperf3` + **`0 HARQ failures`**.
- **Barred cell negative case (`expect = barred`)**:
  - UE decodes MIB, logs `"Cell is barred"`, transmits **no PRACH**, and does **not** reach `NR_RRC_CONNECTED`.

## Runnable SSB Test Cases (31)

| # | Case | Dimension | 3GPP Spec Reference | OCUDU Cell Config | What It Tests in OAI nrUE |
|---:|---|---|---|---|---|
| 1 | `ssb_case_c_baseline` | `pattern_case` | TS 38.213 §4.1 (Case C >3 GHz, `L_max=8`) | `n78`, 20 MHz, 30 kHz, `dl_arfcn=632628`, `pci=1` (`k_SSB=0, off=0`) | Reference baseline (20 CRB SSB, `hrf=0`, `ssb_period=10 ms`, `dmrs_pos=pos2`) |
| 2 | `ssb_period_5ms` | `periodicity` | TS 38.331 `ms5`, TS 38.212 §7.1.1 (`hrf=1`) | `n78`, `ssb.ssb_period=5` | 5 ms SSB period transmitting in both even (`hrf=0`) and odd (`hrf=1`) half-frames |
| 3 | `ssb_period_20ms` | `periodicity` | TS 38.331 `ms20` | `n78`, `ssb.ssb_period=20` | 20 ms SSB periodicity (`ssb-periodicityServingCell=ms20`) |
| 4 | `ssb_case_a_15khz` | `pattern_case` | TS 38.213 §4.1 (Case A, `L_max=4`) | `n3`, 20 MHz, 15 kHz FDD, `dl_arfcn=365000` (`k_SSB=6, off=5`) | Case A `{2,8}+14n`, 15 kHz SCS, `L_max=4` (`N_hf=2` PBCH DMRS) |
| 5 | `ssb_case_a_odd_kssb` | `k_ssb` | TS 38.211 §7.4.3.1 (15 kHz odd `k_SSB`) | `n41`, 20 MHz, 15 kHz TDD, `dl_arfcn=518601` (`k_SSB=11, off=4`) | Odd `k_SSB=11` (max 15 kHz `k_SSB`, 21 CRB SSB span) |
| 6 | `ssb_case_b_30khz` | `pattern_case` | TS 38.213 §4.1 (Case B, `L_max=4`) | `n5`, 20 MHz, 30 kHz FDD, `dl_arfcn=176300` (`k_SSB=22, off=0`) | Case B `{4,8,16,20}+28n` on 30 kHz FDD, `L_max=4`, `k_SSB=22` |
| 7 | `ssb_case_c_below_1p88ghz` | `pattern_case` | TS 38.213 §4.1 (Case C `<1.88 GHz`, `L_max=4`) | `n50` (1.475 GHz), 20 MHz, 30 kHz TDD, `dl_arfcn=295000` (`k_SSB=18, off=2`) | Case C unpaired below 1.88 GHz cutoff (`L_max=4`) |
| 8 | `ssb_case_c_1p88_to_2p4ghz` | `pattern_case` | TS 38.213 §4.1 Rel-16 (Case C `1.88–2.4 GHz`, `L_max=8`) | `n40` (2.35 GHz), 20 MHz, 30 kHz TDD, `dl_arfcn=470000` (`k_SSB=18, off=2`) | Case C unpaired `1.88–2.4 GHz` (`ssb_index=0`) |
| 9 | `ssb_case_c_1p88_to_2p4ghz_idx5` | `pattern_case` | TS 38.213 §4.1 Rel-16 (`1.88–2.4 GHz`, `L_max=8`, `i_SSB=5`) | `n40` (2.35 GHz), 20-slot TDD (`10D1S9U`), `ssb.beams=[{ssb_index: 5}]` | Directly tests Rel-16 `L_max=8` cutoff (1.88 GHz) vs Rel-15 `L_max=4` (2.4 GHz) with `ssb_index >= 4` |
| 9 | `ssb_case_c_2p4_to_3ghz` | `pattern_case` | TS 38.213 §4.1 (Case C `2.4–3 GHz`, `L_max=8`) | `n41` (2.593 GHz), 20 MHz, 30 kHz TDD, `dl_arfcn=518598` (`k_SSB=4, off=6`) | Case C unpaired 2.4–3 GHz with `<3 GHz` `N/M` sync raster and `L_max=8` |
| 10 | `ssb_case_d_fr2_120khz` | `pattern_case` | TS 38.213 §4.1 (Case D FR2 120 kHz, `L_max=64`) | `n257` (27.5 GHz), 100 MHz, 120 kHz TDD (`7D1S2U`), `dl_arfcn=2070833` (`k_SSB=1, off=20`) | FR2 Case D `{4,8,16,20}+28n`, 120 kHz SCS, `L_max=64`, FR2 `k_SSB`/`offsetToPointA` scaling |
| 11 | `ssb_kssb_10_low` | `k_ssb` | TS 38.211 §7.4.3.1 (`k_SSB < 16`) | `n78`, `dl_arfcn=632642` (`k_SSB=10, off=6`) | 21 CRB SSB span with `k_SSB=10` (PBCH 5th bit `a_bar_{A+5}=0`) |
| 12 | `ssb_kssb_16_msb` | `k_ssb` | TS 38.212 §7.1.1 (`k_SSB >= 16`) | `n78`, `dl_arfcn=632636` (`k_SSB=16, off=6`) | PBCH payload 5th bit `a_bar_{A+5}=1` with MIB `ssb-SubcarrierOffset=0` |
| 13 | `ssb_kssb_22_max` | `k_ssb` | TS 38.211 §7.4.3.1 (`k_SSB=22`) | `n78`, `dl_arfcn=632630` (`k_SSB=22, off=6`) | Maximum OCUDU 30 kHz `k_SSB=22` (`ssb-SubcarrierOffset=6` + MSB=1) |
| 14 | `ssb_index_1_lmax8` | `ssb_index` | TS 38.213 §4.1 (`i_SSB=1, L_max=8`) | `n78`, `ssb.beams=[{ssb_index: 1}]` | Non-zero single SSB index 1 (slot 0 symbol 8, PBCH DMRS & scrambling) |
| 15 | `ssb_index_7_lmax8` | `ssb_index` | TS 38.213 §4.1 (`i_SSB=7, L_max=8`) | `n78`, 20-slot TDD (`10D1S9U`), `ssb.beams=[{ssb_index: 7}]` | Maximum FR1 `ssb_index=7` (slot 3 symbol 8, `i_SSB=0b111`) |
| 16 | `ssb_index_3_lmax4` | `ssb_index` | TS 38.213 §4.1 (`i_SSB=3, L_max=4`) | `n3`, 15 kHz FDD, `ssb.beams=[{ssb_index: 3}]` | Maximum `L_max=4` `ssb_index=3` (slot 1 symbol 8, 2-bit DMRS index) |
| 17 | `ssb_multi_2beams` | `multi_ssb` | TS 38.331 `ssb-PositionsInBurst` | `n78`, 2T2R, `ssb.beams=[0, 1]` | 2-SSB burst and per-SSB RACH occasion selection |
| 18 | `ssb_multi_4beams` | `multi_ssb` | TS 38.331 `ssb-PositionsInBurst` | `n78`, 4T4R, 20-slot TDD, `ssb.beams=[0..3]` | 4-SSB burst spanning slots 0–1 |
| 19 | `ssb_multi_8beams` | `multi_ssb` | TS 38.331 `ssb-PositionsInBurst` | `n78`, 4T4R `single_panel_two_one`, 20-slot TDD, `ssb.beams=[0..7]` | Full `L_max=8` burst (`11111111`) spanning slots 0–3 |
| 20 | `ssb_pci_0` | `pci` | TS 38.211 §7.4.2.1 (`PCI=0`) | `n78`, `pci=0` | Lower boundary PCI=0 (`N_ID^(2)=0, v=0`) |
| 21 | `ssb_pci_2` | `pci` | TS 38.211 §7.4.2.1 (`PCI=2`) | `n78`, `pci=2` | PSS root `N_ID^(2)=2`, PBCH DMRS shift `v=2` |
| 22 | `ssb_pci_3` | `pci` | TS 38.211 §7.4.1.4.1 (`PCI=3`) | `n78`, `pci=3` | PBCH DMRS shift `v=3` (covering all 4 shifts `0..3`) |
| 23 | `ssb_pci_1007` | `pci` | TS 38.211 §7.4.2.1 (`PCI=1007`) | `n78`, `pci=1007` | Upper boundary max 3GPP PCI (`N_ID^(1)=335, N_ID^(2)=2`) |
| 24 | `ssb_dmrs_typea_pos3` | `mib_fields` | TS 38.331 MIB `dmrs-TypeA-Position=pos3` | `n78`, `pdcch.dedicated.coreset1_duration=3` | MIB `dmrs-TypeA-Position=pos3` across SIB1, RAR, PDSCH, and PUSCH |
| 25 | `ssb_coreset0_ss0_offset` | `mib_fields` | TS 38.213 Table 13-4/13-11 | `n78`, `pdcch.common={coreset0_index: 10, ss0_index: 9}` (`off=24`) | Non-default CORESET#0 (48 RBs, 1 sym, `offsetToPointA=24`) and SS#0 (`O=5, M=2`) |
| 26 | `ssb_ss0_nonzero_sym` | `mib_fields` | TS 38.213 Table 13-11 row 10 | `n78`, `pdcch.common={ss0_index: 10}` | Non-zero Type0-PDCCH starting symbol (`first_symbol=1`) |
| 27 | `ssb_prach_ro_half` | `prach_ssb` | TS 38.331 `ssb-perRACH-Occasion=oneHalf` | `n78`, `prach.nof_ssb_per_ro="1/2"` | Fractional SSB-per-RO (`1/2`) |
| 28 | `ssb_prach_ro_eighth` | `prach_ssb` | TS 38.331 `ssb-perRACH-Occasion=oneEighth` | `n78`, `prach.nof_ssb_per_ro="1/8"` | Minimum fractional SSB-per-RO (`1/8`) |
| 29 | `ssb_pss_sss_3db_power` | `power` | TS 38.213 §4.1, TS 38.331 | `n78`, `ssb={pss_to_sss_epre_db: 3, ssb_block_power_dbm: -40}` | +3 dB PSS-to-SSS EPRE boost and low `ss-PBCH-BlockPower` |
| 30 | `ssb_mib_cell_barred` | `mib_fields` | TS 38.331 MIB `cellBarred=barred` | `n78`, `cell_barred=true, intra_freq_reselection=false` | **Negative test**: UE decodes MIB, logs barred, and sends no PRACH |

## 3GPP SSB Cases OCUDU Cannot Run (13)

Every entry below was verified directly against `repo_ocudu/ocudu-main/` (commit `34c973a`):

| # | Case | Dimension | 3GPP Spec Reference | OCUDU Source Reference | Reason OCUDU Cannot Run |
|---:|---|---|---|---|---|
| 1 | `ssb_mixed_numerology` | `numerology` | TS 38.211 §7.4.3.1, TS 38.213 §13 | `du_high_config_validator.cpp:2130-2135`, `du_cell_config_validation.cpp:350`, `ssb_mapping.cpp:55` | OCUDU rejects `ssb_scs != common_scs` (e.g., 15 kHz SSB in 30 kHz carrier, 30 kHz SSB in 15 kHz carrier, 120 kHz SSB in 60 kHz FR2 carrier). |
| 2 | `ssb_case_e_240khz` | `pattern_case` | TS 38.213 §4.1 (Case E, 240 kHz) | `du_cell_config_validation.cpp:358-359`, `ssb_scheduler.cpp:74-76` | OCUDU enforces `ssb_scs == 120 kHz` on FR2 and has no scheduler allocator for Case E (240 kHz). |
| 3 | `ssb_period_40_80_160ms` | `periodicity` | TS 38.331 `ms40`, `ms80`, `ms160` | `du_high_config_cli11_schema.cpp:606-608` | CLI11 enum restricts `cell_cfg.ssb.ssb_period` to `{5, 10, 20}` ms. |
| 4 | `ssb_odd_kssb_30khz` | `k_ssb` | TS 38.211 §7.4.3.1 (`k_SSB` odd on 30 kHz) | `du_cell_config_validation.cpp:411`, `ssb_freq_position_generator.cpp:204-209` | OCUDU PHY requires SSB subcarriers aligned to the 30 kHz CRB grid (`k_SSB % 2 == 0`). |
| 5 | `ssb_no_sib1_gscn_redirect` | `k_ssb` | TS 38.213 §13 (`k_SSB` 24..31 FR1 / 12..15 FR2) | `du_cell_config_validation.cpp:394,409`, `ssb_freq_position_generator.cpp:240-356` | OCUDU caps `k_SSB <= 11` (15 kHz) / `<= 23` (30 kHz) and only derives SIB1-bearing GSCN positions. |
| 6 | `ssb_fr2_index_8_to_63` | `ssb_index` | TS 38.212 §7.1.1 (FR2 `ssb_index` 8..63, PBCH 3 MSB bits) | `du_cell_config_validation.cpp:364-368` | DU cell validator caps `ssb_idx < MAX_NOF_SS0_SSB_CANDIDATES` (= 8), even on FR2 `L_max=64`. |
| 7 | `ssb_hrf1_only_period_ge_10ms` | `half_frame` | TS 38.213 §4.1 (`hrf=1` only when period >= 10 ms) | `ssb_scheduler.cpp:52-55` | SSB bursts always start at slot 0 of `ssb_period` (`hrf=0`); `hrf=1` only occurs alongside `hrf=0` when `ssb_period == 5 ms`. |
| 8 | `ssb_coreset0_mux_pattern2_3` | `mib_fields` | TS 38.213 Tables 13-7..13-10 (Pattern 2 & 3) | `pdcch_type0_helpers.cpp:29` | Scheduler asserts `coreset0_param.pattern == mplx_pattern1`; Patterns 2 and 3 are unsupported. |
| 9 | `ssb_fr1_ss0_start_sym_ge_2` | `mib_fields` | TS 38.213 Table 13-11 rows 11, 13, 15 | `ssb_freq_position_generator.cpp:131-135` + PDSCH `S` validation | Rejected when `start_symbol + duration` pushes PDSCH start `S > 3` (e.g., `ss0_index=15` fails with `Invalid PDSCH S (4 > 3)`). |
| 10 | `ssb_prach_nof_ssb_per_ro_gt_1` | `prach_ssb` | TS 38.331 `nof_ssb_per_ro in {2, 4, 8, 16}` | `du_high_config_cli11_schema.cpp:1866-1879` | CLI11 only accepts `{"1/8", "1/4", "1/2", "1"}`; multiple SSBs sharing one RACH occasion are unsupported. |
| 11 | `ssb_multi_ssb_fractional_ro_or_fdm` | `prach_ssb` | TS 38.213 §8.1 (multi-SSB + RO < 1 / `msg1_fdm > 1` / Other-SI on SS#0) | `du_cell_config_validation.cpp:370-389` | With >1 transmitted SSB, OCUDU requires `nof_ssb_per_ro == 1`, `msg1_fdm == 1`, and no SI on SS#0. |
| 12 | `ssb_per_ssb_phy_beamforming` | `beamforming` | TS 38.213 §4.1 (distinct PHY beam weights per SSB) | `ssb_configuration.h:168-170` | OCUDU PHY does not apply per-SSB beamforming weights yet (all SSBs use the same beam in PHY). |
| 13 | `ssb_nru_shared_spectrum_qcl` | `shared_spectrum` | TS 38.213 §4.1 Rel-16 NR-U (`L_max=10/20`, QCL `Q`, n46 10 MHz) | `ssb_configuration.h:40`, `du_high_config_validator.cpp:1661-1664` | `ssb_bitmap_t` supports only `L_max in {4, 8, 64}` without NR-U QCL, and band n46 requires >= 20 MHz. |

## Latest Results

See [`docs/SSB_RESULTS.md`](SSB_RESULTS.md) (Markdown summary) and [`docs/ssb_verdicts.json`](ssb_verdicts.json) (structured verdicts) for the recorded `--core` run against OAI nrUE (`23 PASS`, `7 INCOMPLETE`, `1 FAIL`, `13 OCUDU-unsupported`).

## Usage

```bash
# List all runnable and OCUDU-unsupported SSB cases
make ssb-list

# Run full SSB conformance suite in --core mode (ping + bi-directional iperf3 + 0 HARQ failures)
make ssb-core

# Run a single dimension or specific cases
make ssb-core DIMENSION=k_ssb
make ssb-core CASES=ssb_case_c_1p88_to_2p4ghz,ssb_case_d_fr2_120khz
```
