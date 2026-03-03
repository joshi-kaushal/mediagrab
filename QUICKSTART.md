# MediaGrab - Quick Start Guide

Get MediaGrab running in 5 minutes!

## Step 1: Get YouTube Cookies (Required)

YouTube requires authentication to download videos. Export your browser cookies:

### Chrome/Edge
1. Install extension: [Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
2. Go to [youtube.com](https://youtube.com) and log in
3. Click the extension icon
4. Click "Export" - saves `cookies.txt` to Downloads
5. Move `cookies.txt` to the `mediagrab-claude` folder

### Firefox
1. Install extension: [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)
2. Go to [youtube.com](https://youtube.com) and log in
3. Click the extension icon
4. Click "Current Site" - downloads `cookies.txt`
5. Move `cookies.txt` to the `mediagrab-claude` folder

## Step 2: Start Backend (Docker)

```powershell
# In the mediagrab-claude directory
docker-compose up -d
```

Wait ~1 minute for build to complete. Check it's running:
```powershell
docker-compose logs -f
```

You should see: `✓ YouTube cookies loaded from: /app/cookies.txt`

## Step 3: Start Frontend

```powershell
cd frontend
npm run dev
```

## Step 4: Use MediaGrab

Open [http://localhost:3000](http://localhost:3000)

Try this YouTube URL: `https://www.youtube.com/watch?v=dQw4w9WgXcQ`

1. Paste the URL
2. Click "Fetch Info"
3. Choose Audio/Video and quality
4. Click "Start Download"
5. File downloads automatically when complete!

## Troubleshooting

### "Failed to fetch media info"
- Check cookies.txt is in the right location
- Check YouTube cookies are recent (export fresh ones)
- Try a popular video (1M+ views)

### Backend not starting
```powershell
# Check Docker logs
docker-compose logs backend

# Restart
docker-compose restart backend
```

### Frontend not starting
```powershell
cd frontend
rm -rf node_modules
npm install
npm run dev
```

### "CORS error"
- Make sure backend is on port 8000
- Make sure frontend is on port 3000
- Check `.env` file in frontend folder

## Need Help?

Check the full [README.md](../README.md) for detailed documentation.
