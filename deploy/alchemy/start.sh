#!/bin/bash
set -euo pipefail
umask 077
data=/var/data
mountpoint -q "$data" || { echo 'Pilot requires a persistent disk for the index and request counter'; exit 1; }
if [[ "$(id -u)" == 0 ]]; then
  install -d -m 0700 -o ord -g ord "$data/pilot"
  exec runuser -u ord -- "$0"
fi
export ORD_BUDGET_DB="$data/pilot/budget.sqlite"
export ORD_DATA_DIR="$data/pilot/index"
export ORD_CHAIN=mainnet
export ORD_BITCOIN_RPC_URL=http://127.0.0.1:18333
export ORD_BITCOIN_RPC_USERNAME=loopback ORD_BITCOIN_RPC_PASSWORD=loopback
export ORD_HEIGHT_LIMIT=1000 ORD_INDEX_CACHE_SIZE=67108864 ORD_INDEX_RUNES=true
python3 /opt/ord/relay.py &
relay=$!
ordpid=
cleanup() {
  trap - EXIT TERM INT
  [[ -z "$ordpid" ]] || kill -TERM "$ordpid" 2>/dev/null || :
  kill -TERM "$relay" 2>/dev/null || :
  wait || :
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
# Check readiness via TCP only, without consuming Alchemy quota.
python3 - "$relay" <<'PY'
import os, socket, sys, time
for _ in range(50):
    os.kill(int(sys.argv[1]), 0)
    try:
        socket.create_connection(("127.0.0.1", 18333), 0.2).close()
        break
    except OSError:
        time.sleep(.1)
else:
    raise SystemExit("Relay is unavailable")
PY
# ord doesn't need the Alchemy key in its environment.
unset ALCHEMY_BITCOIN_KEY
ord server --address 0.0.0.0 --http-port "${PORT:-10000}" &
ordpid=$!
wait -n "$relay" "$ordpid"
exit 1
