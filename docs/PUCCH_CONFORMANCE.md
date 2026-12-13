# 3GPP PUCCH Conformance Test Suite (OCUDU Reference -> OAI nrUE)

This document catalogs the 3GPP NR PUCCH test matrix driven by [src/pucch_suite.py](../src/pucch_suite.py), using OCUDU gNB (`34c973a`) as the 3GPP reference standard to exercise OAI nrUE across every PUCCH dimension exposed by OCUDU, and explicitly records every 3GPP PUCCH feature that OCUDU itself cannot run.

## How to Run

```bash
# List all runnable cases and OCUDU-unsupported cases
make pucch-list

# Run the full suite in --core mode (Open5GS 5GC + ping + UL/DL iperf3 + 0 HARQ failures)
make pucch-core DURATION=20 PAYLOAD_DURATION=2

# Filter by dimension or case names
make pucch-core DIMENSION=format_3
make pucch-core CASES=pucch_f0_f2_base,pucch_f4_occ_len4
```

## Pass Standard (`--core` mode)

Every runnable case must achieve:
- NG Setup, RRC Setup, RRC Connected, 5G Registration, PDU Session Established (UE & gNB)
- `oaitun_ue1` interface up, 3/3 ICMP `ping`
- Bi-directional UL & DL `iperf3` payload
- **0 HARQ failures** (no gNB DL NACK / UL CRC KO, no UE DL/UL retransmission)

## Runnable PUCCH Test Cases (45)

| # | Case | Dimension | 3GPP Reference | Description |
|---:|---|---|---|---|
| 1 | `pucch_baseline` | `baseline` | TS 38.213 §9.2.1 | Baseline n78 20 MHz 30 kHz TDD: PUCCH Format 1 + Format 2, common=11, SR=40 ms, min_k1=4 |
| 2 | `pucch_f0_f2_base` | `format_0` | TS 38.211 §6.3.2.3 | n78 30 kHz TDD PUCCH Format 0 (Set 0 & SR) + Format 2 (Set 1 & CSI) |
| 3 | `pucch_f0_intraslot_hop` | `format_0` | TS 38.211 §6.3.2.3 / TS 38.213 §9.2.1 | PUCCH Format 0 with intra-slot frequency hopping enabled between 2 symbols |
| 4 | `pucch_f0_common_0` | `format_0` | TS 38.213 Table 9.2.1-1 row 0 | Common PUCCH resource set index 0 (Format 0, initial CS {0,3}, RB_BWP_offset=0) |
| 5 | `pucch_f0_common_2` | `format_0` | TS 38.213 Table 9.2.1-1 row 2 | Common PUCCH resource set index 2 (Format 0, initial CS {0,4,8}, RB_BWP_offset=3) |
| 6 | `pucch_f0_f2_15k_fdd` | `format_0` | TS 38.211 §6.3.2.3 | Band n3 20 MHz 15 kHz FDD with PUCCH Format 0 + Format 2 |
| 7 | `pucch_f1_occ_enabled` | `format_1` | TS 38.211 §6.3.2.4.1 | PUCCH Format 1 with time-domain orthogonal cover code (OCC) multiplexing enabled |
| 8 | `pucch_f1_cs_1` | `format_1` | TS 38.211 §6.3.2.4.1 | PUCCH Format 1 with 1 cyclic shift per PRB (small cell pool) |
| 9 | `pucch_f1_cs_6` | `format_1` | TS 38.211 §6.3.2.4.1 | PUCCH Format 1 with 6 cyclic shifts per PRB (step = 2) |
| 10 | `pucch_f1_cs_12` | `format_1` | TS 38.211 §6.3.2.4.1 | PUCCH Format 1 with maximum 12 cyclic shifts per PRB (step = 1) |
| 11 | `pucch_f1_intraslot_hop` | `format_1` | TS 38.211 §6.3.2.4 / TS 38.213 §9.2.1 | PUCCH Format 1 with intra-slot frequency hopping across 7+7 symbols |
| 12 | `pucch_f1_common_3` | `format_1` | TS 38.213 Table 9.2.1-1 row 3 | Common PUCCH resource set index 3 (short 4-symbol Format 1, S=10) |
| 13 | `pucch_f1_common_7` | `format_1` | TS 38.213 Table 9.2.1-1 row 7 | Common PUCCH resource set index 7 (10-symbol Format 1, S=4) |
| 14 | `pucch_f1_common_15` | `format_1` | TS 38.213 Table 9.2.1-1 row 15 | Common PUCCH resource set index 15 (14-symbol Format 1, RB_BWP_offset=floor(N_BWP/4)) |
| 15 | `pucch_f2_2rb` | `format_2` | TS 38.211 §6.3.2.5 | PUCCH Format 2 with 2 PRBs (`f2_max_nof_rbs=2`) |
| 16 | `pucch_f2_4rb` | `format_2` | TS 38.211 §6.3.2.5 | PUCCH Format 2 with 4 PRBs (`f2_max_nof_rbs=4`, small cell pool) |
| 17 | `pucch_f2_payload_24` | `format_2` | TS 38.213 §9.2.5.2 | PUCCH Format 2 sized for 24-bit max UCI payload (`f2_max_payload=24`) |
| 18 | `pucch_f2_cr_dot08` | `format_2` | TS 38.213 §9.2.5.2 | PUCCH Format 2 with lowest max code rate `dot08` and 3 PRBs |
| 19 | `pucch_f2_cr_dot60` | `format_2` | TS 38.213 §9.2.5.2 | PUCCH Format 2 with high max code rate `dot60` |
| 20 | `pucch_f2_intraslot_hop` | `format_2` | TS 38.211 §6.3.2.5 / TS 38.213 §9.2.1 | PUCCH Format 2 with intra-slot frequency hopping enabled between 2 symbols |
| 21 | `pucch_f3_base` | `format_3` | TS 38.211 §6.3.2.6 | n78 30 kHz TDD PUCCH Format 1 + Format 3 (1 PRB, QPSK, 14 symbols) |
| 22 | `pucch_f3_2rb` | `format_3` | TS 38.211 §6.3.2.6 | PUCCH Format 3 with 2 PRBs (`f3_max_nof_rbs=2`) |
| 23 | `pucch_f3_4rb` | `format_3` | TS 38.211 §6.3.2.6 | PUCCH Format 3 with 4 PRBs (`f3_max_nof_rbs=4`, `resource_set_size=2`) |
| 24 | `pucch_f3_intraslot_hop` | `format_3` | TS 38.211 §6.3.2.6 / §6.4.1.3.3 | PUCCH Format 3 with intra-slot frequency hopping enabled |
| 25 | `pucch_f3_add_dmrs` | `format_3` | TS 38.211 Table 6.4.1.3.3.2-1 | PUCCH Format 3 with additional DMRS enabled (4 DMRS symbols) |
| 26 | `pucch_f3_pi2bpsk` | `format_3` | TS 38.211 §6.3.2.6.1 | PUCCH Format 3 with $\pi/2$-BPSK modulation enabled (`f3_pi2_bpsk=true`) |
| 27 | `pucch_f3_15k_fdd` | `format_3` | TS 38.211 §6.3.2.6 | Band n3 20 MHz 15 kHz FDD with PUCCH Format 1 + Format 3 |
| 28 | `pucch_f4_occ_len2` | `format_4` | TS 38.211 Table 6.3.2.6.3-1 | n78 30 kHz TDD PUCCH Format 1 + Format 4 with pre-DFT OCC length 2 |
| 29 | `pucch_f4_occ_len4` | `format_4` | TS 38.211 Table 6.3.2.6.3-2 | PUCCH Format 4 with pre-DFT OCC length 4 (`f4_occ_length=4`) |
| 30 | `pucch_f4_intraslot_hop` | `format_4` | TS 38.211 §6.3.2.6 / §6.4.1.3.3 | PUCCH Format 4 with intra-slot frequency hopping enabled |
| 31 | `pucch_f4_add_dmrs` | `format_4` | TS 38.211 Table 6.4.1.3.3.2-1 | PUCCH Format 4 with additional DMRS enabled |
| 32 | `pucch_f4_pi2bpsk` | `format_4` | TS 38.211 §6.3.2.6.1 | PUCCH Format 4 with $\pi/2$-BPSK modulation enabled (`f4_pi2_bpsk=true`) |
| 33 | `pucch_f4_15k_fdd` | `format_4` | TS 38.211 §6.3.2.6 | Band n3 20 MHz 15 kHz FDD with PUCCH Format 1 + Format 4 |
| 34 | `pucch_f1_f2_srs_12sym` | `srs_coexistence` | TS 38.211 §6.3.2.4 | Periodic SRS (2 symbols) shortening dedicated PUCCH Format 1 to 12 symbols |
| 35 | `pucch_f1_f3_srs_12sym` | `srs_coexistence` | TS 38.211 §6.3.2.6 | Periodic SRS (2 symbols) shortening dedicated PUCCH Format 1 & Format 3 to 12 symbols |
| 36 | `pucch_sr_period_5ms` | `sr_and_pool` | TS 38.331 | Fast SR periodicity `sr_period_ms=5.0` (10 slots at 30 kHz TDD) |
| 37 | `pucch_sr_period_80ms` | `sr_and_pool` | TS 38.331 | Long SR periodicity `sr_period_ms=80.0` (160 slots at 30 kHz TDD) |
| 38 | `pucch_sr_period_2ms_15k_fdd` | `sr_and_pool` | TS 38.331 | Fast FDD SR periodicity `sr_period_ms=2.0` (2 slots at 15 kHz FDD) |
| 39 | `pucch_res_set_8_edge2` | `sr_and_pool` | TS 38.213 §9.2.1 | Maximum 8 resources per HARQ-ACK set shifted 2 PRBs inward from BWP edges |
| 40 | `pucch_min_k1_2_30k_tdd` | `timing_k1` | TS 38.213 §9.2.3 | Reduced HARQ-ACK timing `min_k1=2` (`pusch.min_k2=2`) on n78 30 kHz TDD |
| 41 | `pucch_min_k1_1_15k_fdd` | `timing_k1` | TS 38.213 §9.2.3 | Minimum HARQ-ACK timing `min_k1=1` (`pusch.min_k2=1`) on n3 15 kHz FDD |
| 42 | `pucch_rep2_f1_f2` | `repetition` | TS 38.213 §9.2.6 | Forced 2-slot HARQ-ACK PUCCH repetition (`[2,2,2,2]`, threshold 60 dB) on `f1_and_f2` |
| 43 | `pucch_rep4_f1_f3` | `repetition` | TS 38.213 §9.2.6 | Forced up to 4-slot HARQ-ACK PUCCH repetition (`[1,2,4,4]`, thresholds `[60,50]`) on `f1_and_f3` |
| 44 | `pucch_rep2_f1_f4` | `repetition` | TS 38.213 §9.2.6 | Forced 2-slot HARQ-ACK PUCCH repetition (`[1,2,2,2]`, threshold 60 dB) on `f1_and_f4` |
| 45 | `pucch_pw_ctrl_cl_p0_neg80` | `power_control` | TS 38.213 §7.2.1 | Closed-loop PUCCH power control with `p0_nominal=-80` dBm and `target_sinr_f2=10` dB |

## 3GPP PUCCH Cases OCUDU Cannot Run (11)

| # | Case | Dimension | 3GPP Reference | OCUDU Source Constraint | Reason |
|---:|---|---|---|---|---|
| 1 | `pucch_formats_f0_and_f3_or_f4` | `format_combinations` | TS 38.213 §9.2.1 | `du_high_config_cli11_schema.cpp:1359-1374` | Only `{f0_and_f2, f1_and_f2, f1_and_f3, f1_and_f4}` allowed; F0+F3 and F0+F4 are rejected. |
| 2 | `pucch_group_and_sequence_hopping` | `sequence_hopping` | TS 38.211 §6.3.2.2.1 | `ran_cell_config_helper.cpp:254` | Hardcodes `group_hopping = NEITHER`; no `enable`/`disable` or `hoppingId` knob. |
| 3 | `pucch_semistatic_harq_ack_codebook` | `harq_codebook` | TS 38.213 §9.1.2 | `ue_configuration.cpp:162` | Hardcodes `pdsch_harq_ack_cb = dynamic` (Type-2); no Type-1 semi-static codebook. |
| 4 | `pucch_custom_nrof_symbols_and_start_sym` | `time_domain` | TS 38.211 Table 6.3.2.1-1 | `du_high_config_validator.cpp:980,995,1019,1040,1070` | Fixes F0/F2 to 2 symbols and F1/F3/F4 to all non-SRS UL symbols; no 1-sym F0/F2 or custom 4..13-sym allocations. |
| 5 | `pucch_interslot_freq_hopping` | `frequency_hopping` | TS 38.213 §9.2.6 | `du_high_config_cli11_schema.cpp:1388-1484` | Only intra-slot frequency hopping (`f*_intraslot_freq_hop`) is exposed; no inter-slot hopping for repetitions. |
| 6 | `pucch_resource_sets_2_and_3` | `resource_sets` | TS 38.213 §9.2.1 | `du_high_config_validator.cpp:945-946` | Only generates 2 HARQ-ACK PUCCH Resource Sets per UE (Set 0 & Set 1). |
| 7 | `pucch_mixed_common_vs_dedicated_format` | `common_set` | TS 38.213 Table 9.2.1-1 | `du_high_config_validator.cpp:955-967` | Enforces `pucch_resource_common <= 2` for F0 and `>= 3` for F1. |
| 8 | `pucch_simultaneous_harq_csi_and_pusch` | `uci_multiplexing` | TS 38.213 §9.2.5 | `du_high_config_cli11_schema.cpp:1318-1551` | No toggles for `simultaneousHARQ-ACK-CSI` or `simultaneousPUCCH-PUSCH`. |
| 9 | `pucch_custom_k1_list_and_non_numerical_k1` | `timing_k1` | TS 38.213 §9.2.3 | `du_high_config.h:549-552` | Auto-derives `dl-DataToUL-ACK` from `min_k1` in `[1..7]`; no `K1=0`, explicit K1 table, or Rel-16 non-numerical K1. |
| 10 | `pucch_multi_csi_and_subslot_pucch` | `rel16_enhancements` | TS 38.213 §9.2.5 / §9.2.3 | `du_high_config_cli11_schema.cpp:1318-1551` | No `multi-CSI-PUCCH-ResourceList` or Rel-16 sub-slot PUCCH. |
| 11 | `pucch_f4_occ_disable_knob` | `format_4` | TS 38.211 §6.3.2.6.3 | `du_high_config_translators.cpp:1269-1276` | `--f4_enable_occ` is parsed in CLI11 but not wired to `pucch_f4_params`; only `f4_occ_length` `{2, 4}` is applied. |

## Live Run Results

See [PUCCH_RESULTS.md](PUCCH_RESULTS.md) and [pucch_verdicts.json](pucch_verdicts.json) for the live `--core` results against OAI nrUE.
