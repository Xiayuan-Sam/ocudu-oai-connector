# Upstream Patches

Patches stored here are applied by [prepare.py](../scripts/prepare.py) onto the disposable copies under `build/<target>-src/` during `make build` and dry-run verified during `make check`. The pinned snapshots in `repo_ocudu/` and `repo_oai/` are never modified.

Patches are grouped by target directory (`src/patch/ocudu/` or `src/patch/oai/`) and applied in sorted filename order (`-p1`).

## Patch List

| Target | Patch | Upstream file(s) | Matrix case(s) | Summary |
|---|---|---|---|---|
| `oai` | [oai/0001-ue-monitor-common-ss-alongside-dedicated-css.patch](oai/0001-ue-monitor-common-ss-alongside-dedicated-css.patch) | `openair2/LAYER2/NR_MAC_UE/nr_ue_dci_configuration.c` | `n3_20mhz_fdd_b210` | Keep monitoring the SIB1 common search space (`ra-SearchSpace` / CORESET #0) in `RRC_CONNECTED` when `pdcch-Config.list_SS` configures another `common` SearchSpace (e.g. OCUDU `ss2_type: common` on CORESET #1), per 3GPP TS 38.213 §10.1. |
| `oai` | [oai/0002-ue-allow-ul-and-dl-dci-with-same-size-in-slot.patch](oai/0002-ue-allow-ul-and-dl-dci-with-same-size-in-slot.patch) | `openair1/PHY/NR_UE_TRANSPORT/dci_nr.c` | `n3_20mhz_fdd_b210` | Allow decoding both a UL DCI (`0_0`) and a DL DCI (`1_0`) with the same `(rnti, payloadSize)` in one slot (size-aligned per 3GPP TS 38.212 §7.3.1.0), deduplicating identical decoded payloads instead of skipping remaining candidates after the first match. |

*(No OCUDU patches are currently required.)*

## Adding or Verifying Patches

1. Place unified `-p1` diffs under `src/patch/<target>/NNNN-short-description.patch` (where `<target>` is `oai` or `ocudu`).
2. Add a row to the table above.
3. Run `make check` to verify snapshot digests and dry-run apply all patches, then `make unit` and `make build`.
