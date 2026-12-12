#!/usr/bin/env bash
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
# Run the OCUDU gNB with the ZeroMQ radio backend.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD="${OCUDU_BUILD:-$HERE/../../build/ocudu}"
GNB="$BUILD/apps/gnb/gnb"

[[ -x "$GNB" ]] || { echo "gNB binary not found: $GNB (run make build first)" >&2; exit 1; }

# Optional extra args are forwarded, e.g.: ./run_gnb.sh --ru_sdr.expert_cfg.low_phy_dl_throttling 0.9
exec "$GNB" -c "$HERE/../configs/gnb_zmq_n78_20mhz.yml" "$@"
