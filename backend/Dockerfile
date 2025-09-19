# ---- Stage 1: fetch wheels ----
FROM python:3.11-slim AS wheels
ENV PIP_DEFAULT_TIMEOUT=300 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /tmp
COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install --upgrade pip setuptools wheel && \
    pip download --retries 10 --timeout 300 --progress-bar off --dest /wheels \
        -r /tmp/requirements.txt

# ---- Stage 2: runtime image ----
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
      curl ca-certificates tini && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt /app/requirements.txt
COPY --from=wheels /wheels /wheels
RUN python -m pip install --upgrade pip setuptools wheel && \
    pip install --no-index --find-links /wheels --progress-bar off \
        -r /app/requirements.txt

COPY . /app
ENTRYPOINT ["/usr/bin/tini","--"]
CMD ["uvicorn","app.enhanced_api:app","--host","0.0.0.0","--port","8000","--workers","1"]

