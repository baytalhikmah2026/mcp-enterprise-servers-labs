# syntax=docker/dockerfile:1
# One image for all our servers. The name of the server comes last:  docker run ... larkspur:0.6.0 gateway

# 1. The shopping list: which packages, in which versions, with which fingerprints. Everything from uv.lock except us.
FROM ghcr.io/astral-sh/uv:0.14.0-python3.14-trixie-slim@sha256:e77ac878fd4efce2e1def4c187ce5c96b81ad57ef7a744adb29e668650479e02 AS uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app

FROM uv AS list
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-emit-project --quiet --output-file packages.txt

# 2. The workshop. Everything is built here, and this part stays at home.
FROM uv AS build
# Other people's packages first. The list changes rarely, so Docker can keep the result.
COPY --from=list /app/packages.txt ./
RUN --mount=type=cache,target=/root/.cache/uv uv venv .venv && uv pip install --requirements packages.txt
# Our own code last, in a folder of its own. It changes every day.
COPY pyproject.toml README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv uv pip install --no-deps --target own .

# 3. The box that travels: Python, the packages, our code, and nothing else.
FROM python:3.14.11-slim-trixie@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76
COPY --from=build /app/.venv /app/.venv
COPY --from=build /app/own /app/own
ENV PATH=/app/own/bin:/app/.venv/bin:/usr/local/bin:/usr/bin:/bin PYTHONPATH=/app/own \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
WORKDIR /app
USER 65532:65532
ENTRYPOINT ["larkspur-http"]
CMD ["dataroom"]
