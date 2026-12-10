# syntax=docker/dockerfile:1.7

ARG PYTHON_VERSION=3.12

# ---------- build stage: resolve and install dependencies into a venv ----------
FROM python:${PYTHON_VERSION}-slim-bookworm AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /src
# Copy metadata first so the dependency layer is cached across code changes.
COPY pyproject.toml README.md ./
RUN mkdir app && touch app/__init__.py \
 && pip install --upgrade pip setuptools wheel \
 && pip install .

COPY app ./app
RUN pip install --no-deps . \
 && python -m compileall -q /opt/venv

# ---------- test stage: `docker build --target test .` runs the suite ----------
FROM builder AS test
COPY tests ./tests
RUN pip install ".[dev]" && pytest -q

# ---------- runtime stage: minimal, non-root ----------
FROM python:${PYTHON_VERSION}-slim-bookworm AS runtime

ARG VERSION=dev
ARG REVISION=unknown
LABEL org.opencontainers.image.title="platform-control-plane" \
      org.opencontainers.image.description="Internal platform control-plane API" \
      org.opencontainers.image.source="https://github.com/siyaduttsharma/devops-platform" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}"

# Apply OS security patches; no compilers or package caches in the final image.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

COPY --from=builder /opt/venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    CP_ENVIRONMENT=local

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2).status == 200 else 1)"]

# One worker per container: scale horizontally with pods (HPA), not processes.
ENTRYPOINT ["uvicorn", "app.main:app"]
CMD ["--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips", "*", \
     "--no-access-log", "--timeout-graceful-shutdown", "20"]
