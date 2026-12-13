#!/usr/bin/env bash
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
# Run the OAI nrUE against the OCUDU gNB over ZeroMQ.
#
# Parameters that MUST match the gNB cell config (see gnb_zmq_n78_20mhz.yml):
#   -r 51 --numerology 1 -E   -> 23.04 Msps   (matches ru_sdr.srate = 23.04)
#   --band 78                 -> cell_cfg.band
#   -C                        -> cell_cfg.dl_arfcn converted to Hz (printed by the gNB as dl_freq)
#                                "Cell pci=1, bw=20 MHz, 1T1R, ..., dl_freq=3489.42 MHz, dl_ssb_arfcn=<SSB>, ..."
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UE_BIN="${UE_BIN:-$HERE/../../build/oai/nr-uesoftmodem}"
UE_CONF="${UE_CONF:-$HERE/../configs/ue_zmq.conf}"

DL_FREQ_HZ="${DL_FREQ_HZ:-3489420000}"   # cell_cfg.dl_arfcn = 632628
SSB_SC="${SSB_SC:-0}"                   # OAI --ssb = SSB first subcarrier in common_scs = (12*offsetToPointA + k_SSB) / (scs/15)
                                       # (OCUDU cell: offsetToPointA=0, k_SSB=0 -> 0)
NB_TX="${NB_TX:-1}"
NB_RX="${NB_RX:-1}"

[[ -x "$UE_BIN" ]] || { echo "nr-uesoftmodem not found: $UE_BIN (run make build first)" >&2; exit 1; }
# liboai_zmqdevif.so is dlopen()ed by name (common/utils/load_module_shlib.c), so the
# build directory must be reachable through LD_LIBRARY_PATH.
UE_DIR="$(dirname "$UE_BIN")"
[[ -f "$UE_DIR/liboai_zmqdevif.so" ]] || { echo "liboai_zmqdevif.so not found in $UE_DIR" >&2; exit 1; }
export LD_LIBRARY_PATH="$UE_DIR:${LD_LIBRARY_PATH:-}"

ARGS=(
  -r 51 --numerology 1 -E
  --band 78
  -C "$DL_FREQ_HZ"
  --ssb "$SSB_SC"
  --ue-fo-compensation
  --ue-capability-rx2tx 3
  --device.name oai_zmqdevif
  --zmq.[0].tx_channels "tcp://127.0.0.1:${ZMQ_UL_PORT:-2001}"
  --zmq.[0].rx_channels "tcp://127.0.0.1:${ZMQ_DL_PORT:-2000}"
  --RUs.[0].nb_tx "$NB_TX"
  --RUs.[0].nb_rx "$NB_RX"
)
[[ -f "$UE_CONF" ]] && ARGS+=(-O "$UE_CONF")

echo "running: $UE_BIN ${ARGS[*]}"
exec "$UE_BIN" "${ARGS[@]}" "$@"
