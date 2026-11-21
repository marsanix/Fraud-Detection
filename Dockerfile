# syntax=docker/dockerfile:1

# =============================================================
# Raksana AI — Anti-Scam & Risk Advisor
# Production image (Flask + Gunicorn, non-root, healthcheck)
# =============================================================
FROM python:3.12-slim

# Python runtime hygiene
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Runtime configuration (overridable at `docker run -e ...`)
# NOTE: HERMES_API_KEY is deliberately NOT declared here. Secrets must be
# supplied at runtime (docker run -e, docker compose .env, or platform secret
# manager); anything baked into ENV is readable by anyone who pulls the image.
ENV HOST=0.0.0.0 \
    PORT=5000 \
    WEB_CONCURRENCY=4 \
    HERMES_BASE_URL="" \
    HERMES_MODEL=hermes-agent \
    HERMES_TIMEOUT=25

WORKDIR /app

# Create an unprivileged runtime user
RUN groupadd --system --gid 1001 app \
    && useradd --system --uid 1001 --gid app --home-dir /app --no-create-home app

# Install dependencies first so this layer is cached independently of source code
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt "gunicorn==23.0.0"

# Copy application source
COPY --chown=app:app . .

USER app

EXPOSE 5000

# Container health check against the built-in /api/health endpoint
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c 'import os, urllib.request; urllib.request.urlopen("http://127.0.0.1:%s/api/health" % os.environ.get("PORT", "5000"), timeout=3)' || exit 1

# Gunicorn is used instead of the Flask dev server
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT} --workers ${WEB_CONCURRENCY} --threads 2 --timeout 60 --access-logfile - --error-logfile - app:app"]
