FROM rust:1.95-bookworm AS ord-build
WORKDIR /src
COPY . .
RUN cargo build --release --locked --bin ord

FROM debian:bookworm-slim AS bitcoin
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
WORKDIR /tmp
RUN curl -fsSL --retry 3 https://bitcoincore.org/bin/bitcoin-core-32.1/bitcoin-32.1-x86_64-linux-gnu.tar.gz -o core.tar.gz && \
    echo '61545c17c3120fb7412f896d248b11993af04ec8817aad3649c55b2afb044963  core.tar.gz' | sha256sum -c - && \
    tar -xf core.tar.gz --strip-components=2 bitcoin-32.1/bin/bitcoind bitcoin-32.1/bin/bitcoin-cli

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates tini util-linux && rm -rf /var/lib/apt/lists/* && \
    useradd --system --uid 10001 --no-create-home bitcoin
COPY --from=ord-build /src/target/release/ord /usr/local/bin/ord
COPY --from=bitcoin /tmp/bitcoind /tmp/bitcoin-cli /usr/local/bin/
COPY deploy/render/start.sh /usr/local/bin/start-ord
RUN chmod 0755 /usr/local/bin/start-ord
ENV ORD_STORE=/var/data
ENTRYPOINT ["/usr/bin/tini","--","/usr/local/bin/start-ord"]
