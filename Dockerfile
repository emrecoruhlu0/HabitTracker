# syntax=docker/dockerfile:1.7
# ============ Stage 1: builder ============
FROM python:3.11-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --prefix=/install \
        "fastapi>=0.110.0" \
        "uvicorn[standard]>=0.27.0" \
        "sqlalchemy>=2.0.25" \
        "pydantic>=2.5.0" \
        "pydantic-settings>=2.1.0" \
        "psycopg2-binary>=2.9.9" \
        "boto3>=1.34.0" \
        "qrcode[pil]>=7.4" \
        "jinja2>=3.1.3" \
        "python-multipart>=0.0.9" \
        "prometheus-fastapi-instrumentator>=7.0.0" \
        "opentelemetry-api>=1.23.0" \
        "opentelemetry-sdk>=1.23.0" \
        "opentelemetry-instrumentation-fastapi>=0.44b0" \
        "opentelemetry-instrumentation-sqlalchemy>=0.44b0" \
        "opentelemetry-exporter-otlp>=1.23.0" \
        "bcrypt>=4.0.0" \
        "python-jose[cryptography]>=3.3.0" \
        "email-validator>=2.0.0" \
        "alembic>=1.13.0"

# ============ Stage 2: runtime ============
FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH=/install/bin:$PATH \
    PYTHONPATH=/install/lib/python3.11/site-packages

RUN apt-get update && apt-get install -y --no-install-recommends \
        libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -u 1000 app

WORKDIR /app

COPY --from=builder /install /install
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini ./
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

# Entrypoint önce DB migration'larını uygular, sonra uvicorn'u başlatır.
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
