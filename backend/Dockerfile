FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by PyMuPDF / ChromaDB build wheels if needed
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install CPU-only PyTorch first to keep the Docker image small and fast
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir -r requirements.txt

# Pre-download the embedding model at build time so cold starts are fast
ENV HF_HOME=/app/.cache/huggingface
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

COPY . .

# Create writable directories for ChromaDB and uploaded files (Hugging Face Spaces runs as non-root UID 1000)
RUN mkdir -p /app/chroma_store /app/uploads /app/.cache && chmod -R 777 /app/chroma_store /app/uploads /app/.cache

EXPOSE 7860

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
