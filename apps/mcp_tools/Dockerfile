# Lab 51: one image for all of Halcyon's MCP servers; each Deployment picks its server with its command.
# Build from the project root:
#   docker build -f apps/mcp_tools/Dockerfile -t halcyon/mcp-tools:<tag> .
FROM python:3.12.16-slim-trixie
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# Install the locked dependencies first, so this layer is reused when only our code changes.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

COPY apps/ /app/apps/

ENV PATH="/app/.venv/bin:$PATH"
USER 10001
EXPOSE 8080
CMD ["python", "-m", "apps.mcp_tools.market_data"]
