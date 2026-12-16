FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/python-src \
    VOIDAI_BACKEND_HOST=0.0.0.0 \
    VOIDAI_BACKEND_PORT=11435 \
    VOIDAI_BACKEND_HOME=/data

WORKDIR /app
COPY python-src ./python-src
COPY voidai-backend ./voidai-backend

RUN useradd --create-home --uid 10001 voidai \
    && mkdir -p /data \
    && chown -R voidai:voidai /app /data \
    && chmod 0755 /app/voidai-backend/docker-entrypoint.sh

USER voidai
EXPOSE 11435

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:11435/health', timeout=3).read()"

ENTRYPOINT ["/app/voidai-backend/docker-entrypoint.sh"]
