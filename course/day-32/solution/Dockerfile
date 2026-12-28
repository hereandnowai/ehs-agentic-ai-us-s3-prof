# Vita production image. Build from the course root:
#   docker build -f day-32/solution/Dockerfile -t helix/vita:1.0 .
FROM python:3.13-slim

COPY --from=astral/uv:0.13.6 /uv /uvx /bin/

WORKDIR /course
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

# Dependencies first, so code changes do not reinstall them
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev --group deploy --group rag

COPY helix ./helix
COPY data ./data
COPY day-32/solution/app ./app
RUN uv sync --frozen --no-dev --group deploy --group rag && python data/make_db.py

# Run as a normal user, not root
RUN useradd --create-home vita && chown -R vita /course
USER vita

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "--app-dir", "app", "vita_service:app", "--host", "0.0.0.0", "--port", "8000"]
