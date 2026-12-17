# MediaGrab

A clean, privacy-focused universal link grabber for downloading audio, video, image galleries, web articles, and direct files—packaged as a single FastAPI + React Docker container.

## Features

- **1,000+ Video & Audio Sites:** YouTube, X (Twitter), Reddit, Instagram, TikTok, Twitch, Vimeo, SoundCloud, Bandcamp, and more via `yt-dlp`
- **Spotify & Podcasts:** Resolves public Spotify tracks, albums, and playlists via embed metadata + YouTube Music matching (`ytmusicapi`), plus Podcast RSS feeds with ID3 tags
- **Image Galleries & Articles:** Multi-photo carousels (`gallery-dl`), direct file/PDF transfers, and clean web article exports (`trafilatura` to Markdown, standalone HTML, or TXT)
- **Real-Time SSE Progress:** Live progress percentage, speed, ETA, and per-track updates over Server-Sent Events
- **Streaming ZIP Archives & Auto Cleanup:** Playlists and multi-item galleries stream directly as ZIPs; single files and expired jobs purge automatically
- **Privacy-Preserving Quotas:** In-memory daily rate limits (`10` downloads/day per daily salted IP hash) and `20`-track playlist caps without accounts, cookies, or URL logging

## Tech Stack

- **Backend:** FastAPI, `uvicorn`, `yt-dlp[default]`, `ytmusicapi`, `gallery-dl`, `trafilatura`, `feedparser`, `httpx`, `zipstream-ng`, Deno, FFmpeg
- **Frontend:** React 19, TanStack Start / Router, Tailwind CSS v4, TypeScript, Lucide Icons

## Running Locally

### Option 1: Single Docker Container (Recommended / Production Parity)

```bash
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000).

### Option 2: Split Development Servers

#### Backend (requires Python 3.11+, `ffmpeg`, and `deno` on `PATH`)
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend (requires Node.js 20+)
```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Environment Variables

All backend environment variables are optional and work with safe defaults (see [`.env.example`](.env.example)):

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8000` | HTTP port bound by `uvicorn` in Docker |
| `STATIC_DIR` | `static` | Path to built frontend SPA assets |
| `JOB_TTL_SECONDS` | `1800` | Auto-purge TTL for finished/expired jobs |
| `DAILY_DOWNLOAD_LIMIT` | `10` | Per-IP daily download cap (`0` disables) |
| `MAX_PLAYLIST_TRACKS` | `20` | Maximum items downloaded per playlist/feed |
| `RATE_LIMIT_SALT` | *(random)* | Optional fixed salt for daily IP hashes |

## API Endpoints

- `GET /api/health` — Backend health check
- `GET /api/quota` — Remaining daily allowance and playlist track cap
- `GET /api/info?url={url}` — Inspect URL metadata and supported modes
- `POST /api/download` — Queue download job (`{ url, mode, format, quality }`)
- `GET /api/events/{job_id}` — Stream live `JobStatus` updates via SSE
- `GET /api/status/{job_id}` — Fetch current `JobStatus`
- `GET /api/file/{job_id}` — Download completed file or streaming ZIP
- `DELETE /api/job/{job_id}` — Cancel an active job and clean up temp files

## Deployment

Configured for single-container deployment on Railway via [Dockerfile](Dockerfile) and [railway.toml](railway.toml):

1. Stage 1 (`node:22-alpine`) builds the React SPA (`frontend/dist/client`).
2. Stage 2 (`python:3.11-slim`) installs `ffmpeg`, `deno`, and Python dependencies, copies `backend/`, and serves `frontend/dist/client` from FastAPI (`--workers 1`).
