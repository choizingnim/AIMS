FROM ghcr.io/astral-sh/uv:0.11.7 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev && useradd --create-home --uid 10001 sbms && mkdir /data && chown sbms:sbms /data
USER sbms
ENV SBMS_DATA_DIR=/data
EXPOSE 8000
CMD ["aims", "serve", "--host", "0.0.0.0"]
