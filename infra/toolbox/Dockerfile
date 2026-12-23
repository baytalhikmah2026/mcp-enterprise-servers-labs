# syntax=docker/dockerfile:1
# Our toolbox: Linux tools that your own computer may not have. It never holds a server that others can reach.
FROM ghcr.io/astral-sh/uv:0.14.0-python3.14-trixie-slim@sha256:e77ac878fd4efce2e1def4c187ce5c96b81ad57ef7a744adb29e668650479e02 AS uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-emit-project --quiet --output-file packages.txt

# Debian's next version, as it was on 18 December 2026: the first one with a current software TPM
FROM debian:forky-20261218-slim@sha256:bb5ddb306e3f22778718ecf5a431d5238d01301ff307429a3f0ca9f3fbd0015c
RUN sed -i -e 's|^URIs: http://deb.debian.org/debian$|URIs: http://snapshot.debian.org/archive/debian/20261218T000000Z|' \
      -e 's|^URIs: http://deb.debian.org/debian-security$|URIs: http://snapshot.debian.org/archive/debian-security/20261218T000000Z|' \
      /etc/apt/sources.list.d/debian.sources \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends ca-certificates libtss2-tcti-swtpm0t64 swtpm tpm2-tools \
 && rm -rf /var/lib/apt/lists/*
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/python UV_MANAGED_PYTHON=1
COPY --from=uv /usr/local/bin/uv /usr/local/bin/uv
COPY --from=uv /app/packages.txt /app/packages.txt
RUN --mount=type=cache,target=/root/.cache/uv uv venv --python 3.14.11 /app/.venv \
 && uv pip install --python /app/.venv --requirements /app/packages.txt
# Our own package, only as a pointer: the code itself comes in fresh from your project folder at every start
COPY pyproject.toml README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv uv pip install --python /app/.venv --no-deps --editable .
RUN useradd --uid 1000 tools && install -d -o 1000 -g 1000 /state
ENV PATH=/app/.venv/bin:/usr/local/bin:/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
WORKDIR /app
USER 1000:1000
