#!/usr/bin/env bash
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
# Stage both snapshots into build/ and compile the gNB and the UE.
set -euo pipefail
cd "$(dirname "$0")/../.."
jobs="${JOBS:-6}"
# A run must use one executable version from start to finish.
exec 9<Makefile
flock -x 9
[[ ! -L build ]] || { echo "build cannot be a symlink" >&2; exit 1; }
python3 src/scripts/prepare.py
if [[ -z "${MBEDTLS_DIR:-}" && ! -f /usr/include/mbedtls/md.h && -d "$HOME/local/mbedtls/include/mbedtls" ]]; then
    export MBEDTLS_DIR="$HOME/local/mbedtls"
fi
cmake -S build/ocudu-src -B build/ocudu -GNinja -DCMAKE_BUILD_TYPE=Release \
    -DENABLE_ZEROMQ=ON -DENABLE_UHD=OFF -DENABLE_FFTW=OFF -DBUILD_TESTING=OFF \
    -DENABLE_DPDK=OFF -DENABLE_BACKWARD=OFF
# ocu/odu carry the CU/DU split example; gnb is the single-process gNB.
cmake --build build/ocudu --target gnb ocu odu -j "$jobs"
cmake -S build/oai-src -B build/oai -GNinja -DOAI_ZMQ=ON
cmake --build build/oai --target nr-uesoftmodem oai_zmqdevif params_libconfig coding dfts ldpc -j "$jobs"
echo zmq >build/profile
