# syntax=docker/dockerfile:1
FROM python:3.12-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --all-extras --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev --all-extras

FROM python:3.12-slim-trixie
WORKDIR /app
RUN useradd --create-home bench
COPY --from=build --chown=bench /app /app
COPY --chown=bench examples ./examples
COPY --chown=bench bench ./bench
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER bench
ENTRYPOINT ["vbench"]
CMD ["run", "--config", "bench/overhead.yaml"]
