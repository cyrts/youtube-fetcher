# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup & Running

```bash
# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and set YOUTUBE_API_KEY

# Start the server (auto-reloads on file changes)
uvicorn main:app --reload
```

The app runs at http://localhost:8000.

## Architecture

Single-file FastAPI backend (`main.py`) + single-file frontend (`static/index.html`). No database; all data is fetched live from the YouTube Data API v3 on each request.

**Request flow:**
1. `GET /api/videos?channel=<input>` — the only API endpoint
2. `resolve_channel_id()` parses the input (URL / `@handle` / `UC...` ID) into a channel ID
3. The channel's uploads playlist ID is fetched via `channels.list`
4. All video IDs are collected by paginating `playlistItems.list` (50 per page)
5. Video details (title, duration, views, publish date) are batch-fetched via `videos.list` (50 per request)
6. The full list is returned to the frontend as JSON

**Frontend** (`static/index.html`) is self-contained HTML/CSS/JS. Sorting and "Exclude Shorts" filtering are done entirely client-side after the initial fetch. The `StaticFiles` mount at `/` serves it.

## YouTube API Notes

- Quota cost per request: ~1 unit per paginated page (very cheap; default quota is 10,000/day)
- Duration is returned as ISO 8601 (e.g. `PT4M13S`); `parse_duration()` handles edge cases including `P0D` (live streams)
- Channel resolution tries `forHandle` first (modern `@handle` system), then falls back to `forUsername` (legacy)
- API key must be set in `.env` — the app raises HTTP 500 with a clear message if it's missing
