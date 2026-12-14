# Alchemy-backed ord Render pilot

The official upstream ord v0.29.2 binary talks to a loopback-only HTTPS relay.
There is no local or Render-hosted Bitcoin Core node. Alchemy is trusted as the
source of Bitcoin data; this is not independent Bitcoin consensus validation.

The private service is capped at heights 0–999, 2,500 billable RPC method calls
(including each member of a batch and any retries) across restarts on the same
persistent disk, and 5 GB disk. Bitcoin wallet and broadcast methods are blocked.
The pilot indexes only early headers, **not inscriptions or Runes**. It measures
header throughput, RPC count and early disk footprint. It cannot size the
full inscription index; that needs a separate representative measurement.
Check private /r/blockheight and expect 999 on completion. Inspect
/var/data/pilot/index disk use and the budget SQLite counter before stopping.
This service is not publicly exposed and no DNS is changed.

Before applying render-ord-alchemy.yaml, review the new private 1c-2g service
and 5 GB disk in Render. At published rates: $25/month compute plus $1.25/month
disk if left running, excluding taxes and usage overages. Agree on a stop time
before applying. No automatic deploys. Rotate the key previously shared in chat
and provide a fresh dedicated Alchemy Bitcoin key only in the Render secret UI.
Do not put a real key in YAML, GitHub, shell history, or logs.

Once the pilot is live, pause the service as soon as measurements are collected
or by the approved deadline; verify the billing status of the retained disk.
The RPC counter does not stop Render charges.
