# MediaGrab

A full-stack media downloader supporting YouTube, Spotify, SoundCloud, and Podcasts.

## Features

- 🎵 **Multi-Platform Support**: Download from YouTube, Spotify, SoundCloud, and Podcast RSS feeds
- 📦 **Playlist Downloads**: Download entire playlists and albums as a single ZIP file
- 🎨 **Modern UI**: Built with React, TanStack Start, and Tailwind CSS
- 🚀 **Fast Backend**: FastAPI with async processing and job-based downloads
- 🐳 **Docker Ready**: Includes Docker setup with ffmpeg pre-installed
- 📊 **Progress Tracking**: Real-time download progress with speed and ETA
- 🎚️ **Format Options**: Choose audio/video, quality, and format

## Tech Stack

### Backend
- **FastAPI** - Modern Python web framework
- **yt-dlp** - YouTube and SoundCloud downloader
- **spotdl** - Spotify downloader
- **ffmpeg** - Audio/video conversion (in Docker)
- **httpx** - Async HTTP client for podcast downloads

### Frontend
- **React 19** - UI library
- **TanStack Start** - React framework with routing
- **Tailwind CSS 4** - Utility-first CSS
- **TypeScript** - Type-safe JavaScript

## Getting Started

### Prerequisites
- Docker & Docker Compose (recommended)
- OR Python 3.12+ and Node.js 18+ (for local development)

### Option 1: Docker (Recommended)

1. **Create YouTube cookies file** (required for YouTube downloads):
   ```bash
   # Install browser extension to export cookies
   # Chrome/Edge: "Get cookies.txt LOCALLY"
   # Firefox: "cookies.txt"
   # Export cookies from youtube.com to cookies.txt
   # Place it in the project root
   ```

2. **Start the backend**:
   ```bash
   docker-compose up -d
   ```

3. **Start the frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

4. Open [http://localhost:3000](http://localhost:3000)

### Option 2: Local Development

#### Backend
```bash
cd backend
pip install -r requirements.txt

# Install ffmpeg
# Windows: choco install ffmpeg
# macOS: brew install ffmpeg
# Linux: apt-get install ffmpeg

# Create cookies.txt for YouTube (see Docker instructions)

python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend
```bash
cd frontend
cp .env.example .env  # Configure API URL if needed
npm install
npm run dev
```

## Usage

1. **Paste a URL**: Enter a YouTube, Spotify, SoundCloud, or Podcast RSS URL
2. **Preview**: View media information with thumbnail, title, and duration
3. **Configure**: Choose audio/video mode, format, and quality
4. **Download**: Click "Start Download" and watch the progress
5. **Save**: File downloads automatically when complete

### Supported URLs

- **YouTube**: Videos and playlists
  - `https://youtube.com/watch?v=VIDEO_ID`
  - `https://youtube.com/playlist?list=PLAYLIST_ID`

- **Spotify**: Tracks, albums, and playlists
  - `https://open.spotify.com/track/TRACK_ID`
  - `https://open.spotify.com/album/ALBUM_ID`
  - `https://open.spotify.com/playlist/PLAYLIST_ID`

- **SoundCloud**: Tracks and playlists
  - `https://soundcloud.com/artist/track`
  - `https://soundcloud.com/artist/sets/playlist`

- **Podcasts**: RSS feed URLs
  - Any valid podcast RSS feed URL

## API Endpoints

### Backend API (http://localhost:8000)

- `GET /api/info?url={url}` - Get media information
- `POST /api/download` - Start download job
- `GET /api/status/{job_id}` - Get job status and progress
- `GET /api/file/{job_id}` - Download completed file
- `DELETE /api/job/{job_id}` - Cancel a download job
- `GET /api/episodes?url={url}` - Get podcast episodes

## Project Structure

```
mediagrab-claude/
├── backend/
│   ├── main.py           # FastAPI application
│   ├── models.py         # Pydantic models
│   ├── detector.py       # Source detection
│   ├── downloader.py     # Download implementations
│   ├── zipper.py         # Streaming ZIP generator
│   ├── config.py         # Configuration
│   ├── requirements.txt  # Python dependencies
│   └── Dockerfile        # Backend Docker image
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── hooks/        # Custom hooks
│   │   ├── lib/          # Utilities and API client
│   │   └── routes/       # TanStack Router routes
│   ├── package.json      # Node dependencies
│   └── vite.config.ts    # Vite configuration
├── downloads/            # Downloaded files (auto-created)
├── cookies.txt           # YouTube cookies (you provide)
└── docker-compose.yml    # Docker orchestration
```

## Troubleshooting

### YouTube Bot Detection

YouTube has inconsistent bot detection. If downloads fail:

1. **Use cookies**: Export cookies from your browser while logged into YouTube
2. **Popular videos**: Tend to have more lenient checks
3. **VPN/Proxy**: Consider using a different IP if issues persist
4. **Retry**: Sometimes it just works on retry

### CORS Errors

If you see CORS errors, ensure:
- Backend is running on `http://localhost:8000`
- Frontend is running on `http://localhost:3000`
- Check `VITE_API_URL` in frontend `.env` file

### Docker Issues

```bash
# Rebuild containers
docker-compose down
docker-compose up --build

# Check logs
docker-compose logs -f

# Clean volumes
docker-compose down -v
```

## Development

### Adding a New Source

1. Add source detection in `backend/detector.py`
2. Implement downloader in `backend/downloader.py`
3. Add source icon in `frontend/src/components/UrlInput.tsx`
4. Update this README

### Running Tests

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

## License

MIT

## Contributing

Contributions welcome! Please open an issue or PR.

## Acknowledgments

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - YouTube downloader
- [spotdl](https://github.com/spotDL/spotify-downloader) - Spotify downloader
- [TanStack](https://tanstack.com/) - Modern React tooling
- [FastAPI](https://fastapi.tiangolo.com/) - Python web framework
