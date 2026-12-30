# Un agent OpenCode et les outils Rust. Aucun fichier du projet, aucun identifiant.
FROM rust:1.100.1-slim-trixie

ARG OPENCODE=2.7.0
RUN rustup component add clippy rustfmt \
 && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates git ripgrep \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir /tmp/oc \
 && curl -fsSL "https://registry.npmjs.org/@opencode/cli-linux-x64/-/cli-linux-x64-${OPENCODE}.tgz" | tar xz -C /tmp/oc \
 && install -m 755 "$(find /tmp/oc -type f -name opencode | head -1)" /usr/local/bin/opencode \
 && rm -rf /tmp/oc

COPY verifier signaler /usr/local/bin/
RUN chmod 755 /usr/local/bin/verifier /usr/local/bin/signaler \
 && useradd --create-home agent \
 && mkdir -p /travail /sortie /home/agent/.config/opencode \
 && chown -R agent /travail /sortie /home/agent/.config

USER agent
COPY opencode.jsonc AGENTS.md /home/agent/.config/opencode/
ENV CARGO_TARGET_DIR=/tmp/target CARGO_NET_OFFLINE=true
WORKDIR /travail
