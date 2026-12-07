FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock README.md LICENSE.TXT ./
COPY src ./src

RUN uv sync --frozen --no-dev --no-editable

# Reset the uv image entrypoint so we launch the MCP server on stdio.
ENTRYPOINT ["mcp-ip2location-io"]
