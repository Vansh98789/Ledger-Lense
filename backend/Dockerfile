# ── Stage 1: build deps ───────────────────────────────────────────────────────
FROM python:3.13-slim AS builder

# Install uv for fast dependency resolution
RUN pip install --no-cache-dir uv

WORKDIR /app

# Copy dependency files only (layer cache: only re-runs when deps change)
COPY pyproject.toml uv.lock* ./

# Install all dependencies into /app/.venv
RUN uv sync --frozen --no-dev


# ── Stage 2: runtime ──────────────────────────────────────────────────────────
FROM python:3.13-slim

# Install Tesseract OCR binary (needed by pytesseract / scan_ocr_extract.py)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       tesseract-ocr \
       tesseract-ocr-eng \
       libglib2.0-0 \
       libgl1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy the virtualenv built in stage 1
COPY --from=builder /app/.venv /app/.venv

# Copy application source
COPY . .

# Make sure venv is on PATH; keep the fastembed model cache inside the image
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    FASTEMBED_CACHE_PATH=/app/.fastembed \
    PORT=8000

# Download the embedding and reranker models at build time so a restart
# does not re-download them (names must match app/embedding.py and app/retrieval/reranker.py)
RUN python -c "from fastembed import TextEmbedding; from fastembed.rerank.cross_encoder import TextCrossEncoder; TextEmbedding(model_name='BAAI/bge-small-en-v1.5'); TextCrossEncoder(model_name='Xenova/ms-marco-MiniLM-L-6-v2')"

# Default port; Render overrides PORT at runtime
EXPOSE 8000

# Health check for plain Docker (Render uses healthCheckPath in render.yaml)
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://localhost:%s/health' % os.environ.get('PORT', '8000'))"

# Start the server on $PORT (shell form so the variable is expanded)
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
