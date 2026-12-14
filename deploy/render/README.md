# LEAN Ordinals index on Render

This blueprint runs this repository's ord daemon and Bitcoin Core 32.1 in one
private Render service. Core keeps an unpruned node with txindex and REST, opens
outbound Bitcoin peer connections, and binds RPC to loopback using a generated
cookie. Wallet support is disabled. The ord database and Core data persist at
/var/data. Do not publish Bitcoin RPC or give this service a wallet.

Select this branch and Blueprint path render-ord.yaml in Render. Review the
quote before applying. Initial sizing: 2 CPU / 4 GB and a 1,500 GB disk. At
published list prices ($85 compute and $0.25/GB disk), this is $460/month
before taxes, bandwidth, build overages, or workspace charges. Actual disk
availability, backfill time, and disk growth are unverified. Do not use a
third-party redb snapshot. The index includes inscriptions and Runes, not the
optional full sat-location index. Auto-deploy is disabled.

The private HTTP listener is not a readiness guarantee. Before wiring Studio
or BitSOLvm, confirm Core is on mainnet, initialblockdownload is false, txindex
is synced, and ord's height and tip hash agree with Core. Fetch a known real
inscription, such as 24780808, from both content and recursive JSON routes.
Compare the content digest against independent readback and restart to verify
data persistence. If exposing read endpoints later, allowlist routes in a
separate gateway, give untrusted inscription HTML a separate origin, and
keep RPC private. Do not cut over runes.lean.trading until these checks pass.

Local smoke: with the checksum-verified Bitcoin Core 32.1 and upstream ord
0.29.2 binaries on PATH, run bash deploy/render/smoke-regtest.sh. It verifies
three newly mined regtest blocks, the enabled index flags, and persisted
height after a restart. The Docker build compiles this fork from source;
the local smoke is not evidence of a Docker build or mainnet sync.
