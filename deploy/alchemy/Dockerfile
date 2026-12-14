FROM debian:bookworm-slim AS fetch
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
WORKDIR /tmp
RUN curl -fsSL --retry 3 https://github.com/ordinals/ord/releases/download/0.29.2/ord-0.29.2-x86_64-unknown-linux-gnu.tar.gz -o ord.tar.gz && \
    echo '7ca7439add8a521688258b189c5f1ecd0fe32bb83e3eb5557beb81270a21f1ec  ord.tar.gz' | sha256sum -c - && \
    tar -xf ord.tar.gz --strip-components=1 ord-0.29.2/ord
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates python3 tini util-linux && rm -rf /var/lib/apt/lists/* && \
    useradd --system --uid 10001 --no-create-home ord
COPY --from=fetch /tmp/ord /usr/local/bin/ord
RUN ord --version
COPY deploy/alchemy/relay.py /opt/ord/relay.py
COPY deploy/alchemy/start.sh /opt/ord/start.sh
RUN chmod 0755 /opt/ord/start.sh
ENTRYPOINT ["/usr/bin/tini","--","/opt/ord/start.sh"]
