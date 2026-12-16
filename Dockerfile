# Stage 1: Build the React frontend as a static SPA
FROM node:22-alpine AS frontend-builder

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ .
RUN npm run build

# Stage 2: Python FastAPI backend + runtime tools + built frontend
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PORT=8000 \
    STATIC_DIR=/app/static

# Install ffmpeg, curl, unzip, ca-certificates (for Deno & TLS)
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg curl unzip ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Install Deno (default JS runtime for yt-dlp YouTube EJS/n-challenge solving)
RUN curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh

WORKDIR /app

# Install Python dependencies first for better layer caching
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY backend/ ./

# Copy built frontend static assets from Stage 1
COPY --from=frontend-builder /app/frontend/dist/client ./static

# Create downloads directory
RUN mkdir -p downloads

EXPOSE 8000

# Single worker is required because download job state is held in memory
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
