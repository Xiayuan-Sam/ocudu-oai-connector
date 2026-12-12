#!/usr/bin/env bash
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
set -euo pipefail
if [[ ! -f build/profile || "$(<build/profile)" != zmq ]]; then
    echo "Run make build to finish the ZeroMQ build." >&2
    exit 1
fi
exec python3 "$@"
