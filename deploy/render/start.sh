#!/usr/bin/env bash
set -euo pipefail
umask 077
store="${ORD_STORE:-/var/data}"
network="${ORD_NETWORK:-mainnet}"
address="${ORD_BIND:-0.0.0.0}"
case "$network" in
  mainnet) chain=() ;;
  signet) chain=(-signet) ;;
  regtest) chain=(-regtest) ;;
  *) echo "Unsupported network" >&2; exit 2 ;;
esac
if [[ "${RENDER:-}" == true ]]; then
  mountpoint -q "$store" || { echo 'Refusing to index without a persistent disk' >&2; exit 1; }
  [[ "$network" == mainnet ]] || exit 2
fi
if [[ "$(id -u)" == 0 ]]; then
  install -d -m 0700 -o bitcoin -g bitcoin "$store/core" "$store/ord"
  exec runuser -u bitcoin -- "$0"
fi
mkdir -p "$store/core" "$store/ord"
export ORD_BITCOIN_DATA_DIR="$store/core"
export ORD_DATA_DIR="$store/ord"
export ORD_CHAIN="$network"
export ORD_INDEX_RUNES=true
export ORD_BITCOIN_RPC_URL="http://127.0.0.1:${CORE_RPC_PORT:-8332}"
core_args=("${chain[@]}" -datadir="$store/core" -rpcport="${CORE_RPC_PORT:-8332}")
core_pid=
ord_pid=
shutdown() {
  trap - TERM INT EXIT
  if [[ -n "$ord_pid" ]]; then kill -TERM "$ord_pid" 2>/dev/null || :; wait "$ord_pid" || :; fi
  if [[ -n "$core_pid" ]]; then kill -TERM "$core_pid" 2>/dev/null || :; wait "$core_pid" || :; fi
}
trap shutdown EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
bitcoind "${core_args[@]}" -server=1 -rest=1 -txindex=1 -prune=0 -disablewallet=1 \
  -rpcbind=127.0.0.1 -rpcallowip=127.0.0.1 -listen=0 -dbcache=768 -maxconnections=24 -printtoconsole=1 &
core_pid=$!
while ! bitcoin-cli -noipcconnect "${core_args[@]}" getblockchaininfo >/dev/null 2>&1; do
  kill -0 "$core_pid" 2>/dev/null || { echo 'Bitcoin Core exited before RPC became ready' >&2; exit 1; }
  sleep 2
done
ord server --address "$address" --http-port "${PORT:-10000}" &
ord_pid=$!
set +e
wait -n "$core_pid" "$ord_pid"
rc=$?
[[ "$rc" != 0 ]] || rc=1
exit "$rc"
