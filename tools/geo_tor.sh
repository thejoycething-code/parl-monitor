#!/bin/bash
# In-country Tor exits for hosts behind a country-only block (docs/geo-routes.md,
# Chris 10 December 2026). One Tor per country, ExitNodes {cc} StrictNodes 1, so a
# routed request leaves from that country or not at all.
#   tools/geo_tor.sh ensure [cc ...]   start any that are not listening (default: every
#                                      country named in config/geo_routes.yaml)
#   tools/geo_tor.sh status            which are up, and their exit country
#   tools/geo_tor.sh env               print GEO_PROXY_<CC>=... lines for ~/runner/settings
# Ports: SocksPort 9150+i, HTTPTunnelPort 9250+i (i below). ar (9150) is shared with the
# Argentina collector. Data in ~/pm-tor/<cc>. Free; no account.
set -u
cd "$(dirname "$0")/.."
BASE="${GEO_TOR_HOME:-$HOME/pm-tor}"
idx() { case "$1" in ar) echo 0;; us) echo 1;; mx) echo 2;; it) echo 3;; es) echo 4;;
  ca) echo 5;; au) echo 6;; ve) echo 7;; ni) echo 8;; gb) echo 9;; *) echo "";; esac; }
listed() { python3 -c 'import sys; sys.path.insert(0, "."); from src import geo_routes
print(" ".join(sorted(set(geo_routes.load().values()))))'; }
up() { nc -z 127.0.0.1 "$1" >/dev/null 2>&1; }
TOR="$(command -v tor || echo /opt/homebrew/bin/tor)"

ensure_one() {
  local cc="$1" i; i="$(idx "$cc")"
  [ -n "$i" ] || { echo "geo_tor: no port for $cc" >&2; return 1; }
  local socks=$((9150 + i)) http=$((9250 + i)) dir="$BASE/$cc"
  up "$http" && return 0
  mkdir -p "$dir"; chmod 700 "$dir"
  cat > "$dir/torrc" <<RC
DataDirectory $dir/data
SocksPort 127.0.0.1:$socks
HTTPTunnelPort 127.0.0.1:$http
ExitNodes {$cc}
StrictNodes 1
Log notice file $dir/tor.log
RunAsDaemon 1
RC
  "$TOR" -f "$dir/torrc" >/dev/null 2>&1 || { echo "geo_tor: $cc failed to start" >&2; return 1; }
  for _ in $(seq 1 90); do
    grep -q "Bootstrapped 100%" "$dir/tor.log" 2>/dev/null && up "$http" && return 0
    sleep 2
  done
  echo "geo_tor: $cc not bootstrapped after 3 minutes (no exits in $cc?)" >&2; return 1
}

case "${1:-status}" in
  ensure) shift; ccs="${*:-$(listed)}"; rc=0
          for cc in $ccs; do v="GEO_PROXY_$(echo "$cc" | tr a-z A-Z)"
            [ -n "${!v:-}" ] && continue   # paid proxy set: no Tor needed
            ensure_one "$cc" || rc=1; done; exit $rc ;;
  status) for cc in ar us mx it es ca au ve ni gb; do i=$(idx $cc); s=$((9150+i))
            if up "$s"; then echo "$cc up $(curl -s -m 20 --socks5-hostname 127.0.0.1:$s https://ipinfo.io/country)"
            else echo "$cc down"; fi; done ;;
  env)    # A GEO_PROXY_<CC> already set (a paid proxy in ~/runner/env) wins over Tor.
          for cc in $(listed); do i=$(idx "$cc"); v="GEO_PROXY_$(echo "$cc" | tr a-z A-Z)"
            [ -n "${!v:-}" ] && continue
            [ -n "$i" ] && up $((9250 + i)) && echo "$v=127.0.0.1:$((9250 + i))"; done ;;
  *) echo "usage: geo_tor.sh ensure [cc ...] | status | env" >&2; exit 2 ;;
esac
