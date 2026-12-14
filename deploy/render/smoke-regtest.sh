#!/usr/bin/env bash
set -euo pipefail
dir="$(mktemp -d)"
export ORD_STORE="$dir"
export ORD_NETWORK=regtest CORE_RPC_PORT=18493 PORT=19366 ORD_BIND=127.0.0.1
unset RENDER
stop() { if [[ -n "${pid:-}" ]]; then kill "$pid" 2>/dev/null || :; wait "$pid" || :; fi; }
trap 'stop; rm -rf "$dir"' EXIT
start() { bash "$(dirname "$0")/start.sh" >"$dir/service.log" 2>&1 & pid=$!; }
wait_height() {
  for i in $(seq 1 80); do
    [[ "$(curl --max-time 2 -fsS "http://127.0.0.1:$PORT/r/blockheight" 2>/dev/null || true)" == "$1" ]] && return 0
    kill -0 "$pid" 2>/dev/null || break
    sleep 1
  done
  tail -35 "$dir/service.log"
  return 1
}
start
wait_height 0
args=(-noipcconnect -regtest -rpcport=18493 "-datadir=$ORD_STORE/core")
bitcoin-cli "${args[@]}" generatetoaddress 3 bcrt1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqdku202 >/dev/null
wait_height 3
bitcoin-cli "${args[@]}" getindexinfo | python3 -c 'import sys,json; assert json.load(sys.stdin)["txindex"]["synced"]'
curl -fsS -H 'Accept: application/json' "http://127.0.0.1:$PORT/status" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["height"]==3 and d["inscription_index"] and d["rune_index"]'
stop
test -s "$ORD_STORE/ord/regtest/index.redb"
start
wait_height 3
printf 'PASS: indexed three new blocks, verified index flags, and reopened redb after restart\n'
