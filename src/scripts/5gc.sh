#!/usr/bin/env bash
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
# Manage the local Open5GS 5GC used by the core-enabled OCUDU/OAI runs.
#
# The all-in-one image comes from the OCUDU snapshot in repo_ocudu; its default
# subscriber (001010123456780, DNN "internet", SST 1, UE IP 10.45.1.2) already
# matches src/configs/ue_zmq.conf and src/configs/gnb_zmq_with_core.yml.
#
# Usage (the docker group is not active in older shells, hence sg):
#   sg docker -c './src/scripts/5gc.sh up'          # build if needed, start, wait
#   sg docker -c './src/scripts/5gc.sh status'
#   sg docker -c './src/scripts/5gc.sh logs'
#   sg docker -c './src/scripts/5gc.sh down'        # stop container, keep DB volume
#   sg docker -c './src/scripts/5gc.sh down --purge'# stop and delete DB volume
#
# Environment overrides: CORE_CONTAINER, CORE_IMAGE, CORE_NETWORK, CORE_SUBNET,
# CORE_IP, UE_IP_BASE, CORE_VOLUME.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"

CORE_DIR="${CORE_DIR:-$ROOT/repo_ocudu/ocudu-main/docker/open5gs}"
CORE_IMAGE="${CORE_IMAGE:-open5gs-docker}"
CORE_CONTAINER="${CORE_CONTAINER:-open5gs_5gc}"
CORE_NETWORK="${CORE_NETWORK:-open5gsnet}"
CORE_SUBNET="${CORE_SUBNET:-10.53.1.0/24}"
CORE_GW="${CORE_GW:-${CORE_SUBNET%.*}.1}"
CORE_IP="${CORE_IP:-10.53.1.2}"
UE_IP_BASE="${UE_IP_BASE:-10.45.0}"
CORE_VOLUME="${CORE_VOLUME:-open5gs-db}"
# Build containers use the host network so that a proxy listening on 127.0.0.1
# on the host stays reachable (registry access is done by the daemon, see the
# note about registry mirrors in the README of docker/open5gs).
CORE_BUILD_NETWORK="${CORE_BUILD_NETWORK:-host}"
UE_GW="${UE_IP_BASE}.1"

die() { echo "error: $*" >&2; exit 1; }

need_docker() {
  command -v docker >/dev/null || die "docker not installed"
  docker info >/dev/null 2>&1 ||
    die "no access to the docker socket; run this via 'sg docker -c ...' or add your user to the docker group"
}

container_state() {
  docker inspect -f '{{.State.Status}}' "$CORE_CONTAINER" 2>/dev/null || echo "absent"
}

ensure_network() {
  if docker network inspect "$CORE_NETWORK" >/dev/null 2>&1; then
    return
  fi
  echo "creating docker network $CORE_NETWORK ($CORE_SUBNET, gw $CORE_GW)"
  docker network create --subnet="$CORE_SUBNET" --gateway="$CORE_GW" "$CORE_NETWORK" >/dev/null
}

ensure_image() {
  if [[ "${1:-}" != "--rebuild" ]] && docker image inspect "$CORE_IMAGE" >/dev/null 2>&1; then
    return
  fi
  [[ -d "$CORE_DIR" ]] || die "open5gs docker context not found: $CORE_DIR"
  echo "building $CORE_IMAGE (first build pulls Open5GS, MongoDB and Node; ~5-10 min)"
  docker build --network "$CORE_BUILD_NETWORK" --target open5gs -t "$CORE_IMAGE" "$CORE_DIR"
}

wait_ready() {
  local i state
  for i in $(seq 1 "${CORE_WAIT_SECONDS:-90}"); do
    state="$(container_state)"
    if [[ "$state" != "running" ]]; then
      docker logs --tail 30 "$CORE_CONTAINER" >&2 || true
      die "5GC container $CORE_CONTAINER is $state instead of running"
    fi
    if docker exec "$CORE_CONTAINER" ip -br addr show ogstun 2>/dev/null | grep -q "$UE_GW/"; then
      # AMF listens on SCTP 38412; only check when ss is available in the image.
      if ! docker exec "$CORE_CONTAINER" sh -c 'command -v ss >/dev/null' 2>/dev/null ||
         docker exec "$CORE_CONTAINER" ss -lnS 2>/dev/null | grep -q '38412'; then
        echo "5GC ready: ogstun=$UE_GW, AMF=SCTP $CORE_IP:38412, UE pool ${UE_IP_BASE}.0/24"
        return 0
      fi
    fi
    sleep 1
  done
  docker logs --tail 30 "$CORE_CONTAINER" >&2 || true
  die "5GC did not become ready within ${CORE_WAIT_SECONDS:-90}s"
}

cmd_up() {
  local rebuild=""
  if [[ $# -gt 1 || ( $# -eq 1 && "$1" != "--rebuild" ) ]]; then
    die "usage: $0 up [--rebuild]"
  fi
  rebuild="${1:-}"
  need_docker
  ensure_network
  ensure_image "$rebuild"
  if [[ "$rebuild" == "--rebuild" && "$(container_state)" != "absent" ]]; then
    docker rm -f "$CORE_CONTAINER" >/dev/null
    echo "removed $CORE_CONTAINER to recreate from rebuilt image"
  fi
  case "$(container_state)" in
    running) echo "container $CORE_CONTAINER already running" ;;
    exited|created) docker start "$CORE_CONTAINER" >/dev/null; echo "started $CORE_CONTAINER" ;;
    *) [[ -f "$CORE_DIR/open5gs.env" ]] || die "missing $CORE_DIR/open5gs.env"
       # The docker CLI copies the proxy settings of ~/.docker/config.json into
       # every container. Open5GS NFs talk SBI over 127.0.0.x inside the
       # container, which such a proxy would break (NRF registration fails), so
       # the proxy variables are cleared here on purpose.
       docker run -d --name "$CORE_CONTAINER" \
         --net "$CORE_NETWORK" --ip "$CORE_IP" \
         --env-file "$CORE_DIR/open5gs.env" --privileged \
         -e http_proxy= -e https_proxy= -e HTTP_PROXY= -e HTTPS_PROXY= \
         -e ALL_PROXY= -e all_proxy= -e no_proxy=127.0.0.0/8,localhost \
         -v "$CORE_VOLUME:/data/db" \
         "$CORE_IMAGE" ./build/tests/app/5gc -c open5gs-5gc.yml >/dev/null
       echo "created $CORE_CONTAINER ($CORE_IP)" ;;
  esac
  wait_ready
  cmd_status
}

cmd_down() {
  if [[ $# -gt 1 || ( $# -eq 1 && "$1" != "--purge" ) ]]; then
    die "usage: $0 down [--purge]"
  fi
  need_docker
  case "$(container_state)" in
    running|paused|created|exited) docker rm -f "$CORE_CONTAINER" >/dev/null; echo "removed $CORE_CONTAINER" ;;
    *) echo "container $CORE_CONTAINER already absent" ;;
  esac
  if [[ "${1:-}" == "--purge" ]]; then
    docker volume rm "$CORE_VOLUME" >/dev/null 2>&1 && echo "removed volume $CORE_VOLUME" || true
  fi
  echo "network $CORE_NETWORK kept (delete with: docker network rm $CORE_NETWORK)"
}

cmd_status() {
  need_docker
  printf 'container : %s (%s)\n' "$CORE_CONTAINER" "$(container_state)"
  printf 'image     : %s\n' "$(docker image inspect -f '{{.Id}}' "$CORE_IMAGE" 2>/dev/null || echo absent)"
  printf 'network   : %s\n' "$(docker network inspect -f '{{range .IPAM.Config}}{{.Subnet}}{{end}}' "$CORE_NETWORK" 2>/dev/null || echo absent)"
  if [[ "$(container_state)" == "running" ]]; then
    docker exec "$CORE_CONTAINER" ip -br addr show ogstun 2>/dev/null || true
    docker exec "$CORE_CONTAINER" ss -lnS 2>/dev/null | grep 38412 || true
    echo "next: ./src/scripts/run_gnb.sh -c src/configs/gnb_zmq_with_core.yml"
    echo "      sudo setcap cap_net_admin,cap_net_raw+ep build/oai/nr-uesoftmodem"
    echo "      ./src/scripts/run_ue.sh"
  fi
}

cmd_logs() {
  need_docker
  docker logs -f "$CORE_CONTAINER"
}

case "${1:-}" in
  up) shift; cmd_up "$@" ;;
  down) shift; cmd_down "$@" ;;
  status) cmd_status ;;
  logs) cmd_logs ;;
  *) echo "usage: $0 {up [--rebuild]|down [--purge]|status|logs}" >&2; exit 2 ;;
esac
