#!/usr/bin/env bash
# labnet — a self-contained, isolated practice network you attack from the inside.
# Rootless Podman. Nothing here touches your real LAN or the internet-facing host.
#
#   ./lab.sh up       build images, create the network, start every device
#   ./lab.sh down     stop and remove every device + the network
#   ./lab.sh status   show what is running and each device's IP
#   ./lab.sh attack   drop into the attacker box (you hack from here)
#   ./lab.sh rebuild   down, then up
set -uo pipefail

NET=labnet
SUBNET=10.10.10.0/24
GW=10.10.10.1
NET2=labnet_int
SUBNET2=10.20.20.0/24
GW2=10.20.20.1
HERE="$(cd "$(dirname "$0")" && pwd)"

say(){ printf '\033[1;36m[labnet]\033[0m %s\n' "$*"; }

net_up(){
  if ! podman network exists "$NET"; then
    say "creating network $NET ($SUBNET) — DMZ / your segment"
    podman network create --subnet "$SUBNET" --gateway "$GW" "$NET" >/dev/null
  fi
  if ! podman network exists "$NET2"; then
    say "creating network $NET2 ($SUBNET2) — internal, behind the router"
    podman network create --internal --subnet "$SUBNET2" --gateway "$GW2" "$NET2" >/dev/null
  fi
}

build(){
  for img in attacker camera router phone rtspcam; do
    say "building $img image"
    podman build -t "labnet/$img" "$HERE/devices/$img" >/dev/null
  done
}

run(){ # name ip [podman-opts...] image [cmd...]
  local name=$1 ip=$2; shift 2
  podman rm -f "lab-$name" >/dev/null 2>&1
  say "starting $name -> $ip"
  podman run -d --name "lab-$name" --network "$NET" --ip "$ip" --hostname "$name" "$@" >/dev/null
}

up(){
  net_up
  build

  # --- fileserver: anonymous SMB share with planted secrets ---
  run nas 10.10.10.5 \
      -v "$HERE/devices/nas/share:/share:ro" \
      docker.io/dperson/samba \
      -p -s "Public;/share;yes;yes;yes" -g "map to guest = Bad User"

  # --- workstation: DVWA (classic vulnerable web app) ---
  run pc1 10.10.10.10 docker.io/vulnerables/web-dvwa

  # --- IP camera: HTTP admin panel, factory-default creds ---
  run cam1 10.10.10.20 labnet/camera

  # --- router: dual-homed gateway (DMZ + internal), vulnerable admin UI ---
  podman rm -f lab-router >/dev/null 2>&1
  say "starting router -> 10.10.10.2 (DMZ) + 10.20.20.254 (internal)"
  podman run -d --name lab-router --hostname router \
    --network "$NET:ip=10.10.10.2" \
    --network "$NET2:ip=10.20.20.254" \
    labnet/router >/dev/null

  # --- phone: internal only, reachable only after pivoting the router ---
  podman rm -f lab-phone >/dev/null 2>&1
  say "starting phone -> 10.20.20.50 (internal)"
  podman run -d --name lab-phone --hostname phone \
    --network "$NET2:ip=10.20.20.50" \
    labnet/phone >/dev/null

  # --- rtspcam: internal only, real RTSP stream + vulnerable web admin ---
  podman rm -f lab-rtspcam >/dev/null 2>&1
  say "starting rtspcam -> 10.20.20.60 (internal)"
  podman run -d --name lab-rtspcam --hostname rtspcam \
    --network "$NET2:ip=10.20.20.60" \
    labnet/rtspcam >/dev/null

  # --- attacker box: your way in (DMZ only — internal is out of reach) ---
  run attacker 10.10.10.100 labnet/attacker

  echo
  status
  echo
  say "Enter the attacker box with:   ./lab.sh attack"
  say "Then, inside it, start with:   nmap -sn 10.10.10.0/24"
}

down(){
  for n in nas pc1 cam1 router phone rtspcam attacker; do podman rm -f "lab-$n" >/dev/null 2>&1 && say "removed $n"; done
  for net in "$NET" "$NET2"; do podman network exists "$net" && podman network rm "$net" >/dev/null 2>&1 && say "removed network $net"; done
  true
}

status(){
  say "containers:"
  podman ps --filter "name=lab-" --format '  {{.Names}}\t{{.Status}}' 2>/dev/null
  say "DMZ $SUBNET (you are here):"
  for n in attacker router nas pc1 cam1; do
    ip=$(podman inspect "lab-$n" --format "{{(index .NetworkSettings.Networks \"$NET\").IPAddress}}" 2>/dev/null)
    [ -n "$ip" ] && printf '  %-9s %s\n' "$n" "$ip"
  done
  say "internal $SUBNET2 (reach via the router):"
  for n in router phone rtspcam; do
    ip=$(podman inspect "lab-$n" --format "{{(index .NetworkSettings.Networks \"$NET2\").IPAddress}}" 2>/dev/null)
    [ -n "$ip" ] && printf '  %-9s %s\n' "$n" "$ip"
  done
}

case "${1:-}" in
  up)      up ;;
  down)    down ;;
  status)  status ;;
  attack)  exec podman exec -it lab-attacker /bin/bash ;;
  rebuild) down; up ;;
  *) echo "usage: $0 {up|down|status|attack|rebuild}"; exit 1 ;;
esac
