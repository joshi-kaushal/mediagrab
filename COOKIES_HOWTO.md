# How to Export YouTube Cookies

YouTube sometimes blocks automated downloads with bot detection. Using your browser's cookies bypasses this by authenticating as your logged-in YouTube account.

## Quick Method: Browser Extension (Recommended)

### Chrome/Edge/Brave

1. Install: [Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
2. Go to [youtube.com](https://youtube.com) (make sure you're signed in)
3. Click the extension icon
4. Click "Export" → "Current site"
5. Save as `cookies.txt` in the **MediaGrab root directory**

### Firefox

1. Install: [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)
2. Go to [youtube.com](https://youtube.com) (make sure you're signed in)
3. Click the extension icon
4. Click "Export cookies"
5. Save as `cookies.txt` in the **MediaGrab root directory**

---

## Manual Method: Using Browser DevTools

### Chrome/Edge/Brave DevTools

1. Go to [youtube.com](https://youtube.com) and sign in
2. Press `F12` to open DevTools
3. Go to **Application** tab → **Cookies** → `https://www.youtube.com`
4. Right-click in the cookies list → **Copy all as cURL**
5. Use an online converter like [curl-to-cookies.txt](https://www.digminecraft.com/generators/curl_converter.php) to convert to Netscape format
6. Save as `cookies.txt` in the **MediaGrab root directory**

### Firefox DevTools

1. Go to [youtube.com](https://youtube.com) and sign in
2. Press `Shift + F9` to open Storage Inspector
3. Click **Cookies** → `https://www.youtube.com`
4. Export using the extension method (easier)

---

## Using yt-dlp's Built-in Cookie Extraction

If you have yt-dlp installed locally:

```bash
# Extract from Chrome
yt-dlp --cookies-from-browser chrome --cookies cookies.txt "https://youtube.com"

# Extract from Firefox  
yt-dlp --cookies-from-browser firefox --cookies cookies.txt "https://youtube.com"

# Extract from Edge
yt-dlp --cookies-from-browser edge --cookies cookies.txt "https://youtube.com"
```

This creates `cookies.txt` automatically.

---

## File Location

Place `cookies.txt` in the **root directory** of MediaGrab:

```
mediagrab-claude/
├── backend/
├── docker-compose.yml
├── cookies.txt          ← HERE
└── ...
```

**Important:**
- Cookie file is automatically git-ignored (contains auth tokens)
- Cookies expire - if downloads start failing, re-export fresh cookies
- Never share your cookies file - it gives access to your YouTube account

---

## Verify Cookie File Works

After placing `cookies.txt`, restart the backend:

```bash
docker-compose down
docker-compose up --build -d
```

Check logs to see if cookies are loaded:

```bash
docker logs mediagrab-claude-backend-1
```

You should see startup messages. Try downloading a video - it should work now!

---

## Troubleshooting

**"Sign in to confirm you're not a bot" still appears:**
- Make sure `cookies.txt` is in the root directory (not in `backend/`)
- Verify the file is in Netscape format (starts with `# Netscape HTTP Cookie File`)
- Re-export cookies (they may have expired)
- Make sure you're signed into YouTube in your browser

**Cookies expire:**
- YouTube cookies typically last 1-2 weeks
- Re-export when downloads start failing

**Still not working:**
- Check Docker logs: `docker logs mediagrab-claude-backend-1`
- Verify file permissions (cookies.txt should be readable)
- Try a different browser's cookies

---

## Security Note

⚠️ **Never commit `cookies.txt` to Git!**  

The file is already in `.gitignore`, but be careful:
- Contains your YouTube authentication
- Anyone with your cookies can access your YouTube account
- Don't share the file or post it anywhere

---

Need more help? Check:
- [yt-dlp Cookie Documentation](https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp)
- [YouTube Cookie Export Guide](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies)
