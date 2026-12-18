FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements-core.txt ./
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install -r requirements-core.txt

FROM python:3.12-slim AS runner

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AGUILA_DB_PATH=/app/data/aguila_v2.db \
    AGUILA_EVIDENCE_DIR=/app/data/evidence

RUN useradd --create-home --shell /bin/sh aguila
WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY aguila ./aguila
COPY config ./config
COPY data/fixtures ./data/fixtures

RUN mkdir -p /app/data/evidence && chown -R aguila:aguila /app
USER aguila

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')" || exit 1

CMD ["uvicorn", "aguila.backend.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
