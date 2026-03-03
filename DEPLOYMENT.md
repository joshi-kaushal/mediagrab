# 🚀 Deployment Guide

This guide explains how to deploy MediaGrab in production environments where YouTube blocks server IPs.

## 🔍 The Problem

Your local script works fine, but in Docker/VPS environments, YouTube detects automated access and blocks requests with:
```
ERROR: Sign in to confirm you're not a bot
```

This happens because:
- YouTube recognizes server IPs (AWS, DigitalOcean, Docker NAT, etc.) as non-residential
- Standard cookies aren't enough anymore
- YouTube requires `po_token` and `visitor_data` for server environments

---

## ✅ Solution 1: YouTube po_token (Recommended for Docker/VPS)

### Step 1: Extract po_token

**Option A: Browser Extension (Easiest)**
1. Install [YAPO-e-L Extension](https://github.com/ArchGryphon9362/YAPO-e-L) for Chrome/Firefox
2. Go to youtube.com (make sure you're logged in)
3. Click the extension icon
4. Copy both `po_token` and `visitor_data`

**Option B: Manual Extraction**
1. Go to youtube.com in your browser (logged in)
2. Open Developer Tools (F12)
3. Go to: Application tab → Cookies → https://www.youtube.com
4. Find and copy:
   - `po_token` cookie value
   - `VISITOR_INFO1_LIVE` value (this is visitor_data)

### Step 2: Configure for Deployment

#### For Docker:
1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and add your tokens:
   ```env
   YOUTUBE_PO_TOKEN=your_po_token_here
   YOUTUBE_VISITOR_DATA=your_visitor_data_here
   ```

3. Update `docker-compose.yml` to use `.env`:
   ```yaml
   env_file:
     - .env
   ```

4. Rebuild and restart:
   ```bash
   docker-compose down
   docker-compose up -d --build
   ```

#### For VPS (without Docker):
1. Export environment variables:
   ```bash
   export YOUTUBE_PO_TOKEN="your_po_token"
   export YOUTUBE_VISITOR_DATA="your_visitor_data"
   ```

2. Start the backend:
   ```bash
   cd backend
   python main.py
   ```

### Notes:
- ✅ Works on any VPS/cloud service
- ✅ Tokens last ~6 months
- ⚠️ Need to refresh tokens periodically
- ⚠️ Must use cookies.txt + po_token together

---

## ✅ Solution 2: Run Locally (For Personal Use)

If you're only using this on your local machine, skip Docker entirely:

### Step 1: Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Start Backend
```bash
python main.py
```

Backend runs on `http://localhost:8000`

### Step 3: Update Frontend API URL
Edit `frontend/src/lib/api.ts`:
```typescript
const API_URL = "http://localhost:8000";
```

### Notes:
- ✅ Works immediately (no po_token needed)
- ✅ Uses your local IP (trusted by YouTube)
- ❌ Only works on your machine
- ❌ Not accessible remotely

---

## ✅ Solution 3: Cloudflare Tunnel (Local → Public)

Run backend locally but expose it publicly via Cloudflare Tunnel:

### Step 1: Install Cloudflare Tunnel
```bash
# Windows
winget install Cloudflare.cloudflared

# Mac
brew install cloudflare/tap/cloudflared

# Linux
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared-linux-amd64.deb
```

### Step 2: Start Backend Locally
```bash
cd backend
python main.py
```

### Step 3: Expose via Tunnel
```bash
cloudflared tunnel --url http://localhost:8000
```

You'll get a public URL like: `https://random-subdomain.trycloudflare.com`

### Notes:
- ✅ Backend runs locally (no bot detection)
- ✅ Accessible from anywhere
- ✅ Free SSL certificate
- ⚠️ Tunnel URL changes each restart (unless you configure a permanent domain)

---

## ✅ Solution 4: Residential Proxy (Advanced)

Route Docker traffic through a residential proxy to avoid detection:

### Add proxy to docker-compose.yml:
```yaml
services:
  backend:
    environment:
      - HTTP_PROXY=http://your-proxy:port
      - HTTPS_PROXY=http://your-proxy:port
```

### Notes:
- ✅ Works with any deployment
- ✅ Fully automated
- ❌ Costs money ($5-50/month)
- ❌ Additional complexity

---

## 🎯 Which Solution Should You Use?

| Use Case | Best Solution | Difficulty |
|----------|--------------|------------|
| **Personal use only** | Run locally (Solution 2) | ⭐ Easy |
| **Share with friends** | Cloudflare Tunnel (Solution 3) | ⭐⭐ Medium |
| **Deploy on VPS/Cloud** | po_token (Solution 1) | ⭐⭐⭐ Medium |
| **Large scale production** | Residential Proxy (Solution 4) | ⭐⭐⭐⭐ Hard |

---

## 🐛 Troubleshooting

### Still getting "bot" errors after setting po_token:

1. **Check tokens are loaded**:
   ```bash
   docker logs mediagrab-claude-backend-1 | grep po_token
   ```
   Should see: `🔑 Using YouTube po_token for server deployment`

2. **Tokens expired**: Extract fresh ones (they last ~6 months)

3. **Still failing**: Your VPS IP might be heavily flagged
   - Try a different VPS provider
   - Use residential proxy
   - Use Cloudflare Tunnel pointing to local machine

### Docker not loading .env file:

Make sure you add `env_file` to docker-compose.yml:
```yaml
services:
  backend:
    env_file:
      - .env
```

### Testing if tokens work:

```bash
docker exec mediagrab-claude-backend-1 python test_ytdlp.py
```

Should see: `✅ SUCCESS: [video title]`

---

## 📝 Summary

**For development/personal use**: Run locally without Docker
**For production deployment**: Get po_token and use Docker
**For sharing without VPS**: Use Cloudflare Tunnel

The code is now production-ready! Your choice depends on your deployment needs.
