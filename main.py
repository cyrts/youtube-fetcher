import re
import os
from urllib.parse import urlparse
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
import httpx
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="YouTube Channel Browser")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
BASE_URL = "https://www.googleapis.com/youtube/v3"


def parse_duration(duration: str) -> int:
    match = re.fullmatch(
        r'P(?:\d+Y)?(?:\d+W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?',
        duration or ""
    )
    if not match:
        return 0
    days, hours, minutes, seconds = (int(x or 0) for x in match.groups())
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def format_duration(secs: int) -> str:
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


async def resolve_channel_id(client: httpx.AsyncClient, raw: str) -> str:
    raw = raw.strip().rstrip("/")

    # Already a channel ID
    if re.fullmatch(r'UC[\w-]{22}', raw):
        return raw

    # Extract from full URL
    if "youtube.com" in raw:
        path_parts = urlparse(raw).path.strip("/").split("/")
        if path_parts[0] == "channel" and len(path_parts) > 1:
            return path_parts[1]
        handle = path_parts[-1].lstrip("@") or (path_parts[-2].lstrip("@") if len(path_parts) > 1 else "")
    elif raw.startswith("@"):
        handle = raw[1:]
    else:
        handle = raw.lstrip("@")

    if not handle:
        raise HTTPException(400, "Could not parse channel identifier")

    # Try forHandle (modern @handle system)
    resp = await client.get(f"{BASE_URL}/channels", params={
        "part": "id", "forHandle": handle, "key": YOUTUBE_API_KEY
    })
    items = resp.json().get("items", [])
    if items:
        return items[0]["id"]

    # Fallback: legacy username
    resp = await client.get(f"{BASE_URL}/channels", params={
        "part": "id", "forUsername": handle, "key": YOUTUBE_API_KEY
    })
    items = resp.json().get("items", [])
    if items:
        return items[0]["id"]

    raise HTTPException(404, f"Channel not found: {raw!r}")


@app.get("/api/videos")
async def get_videos(channel: str = Query(..., description="Channel URL, @handle, or channel ID")):
    if not YOUTUBE_API_KEY:
        raise HTTPException(500, "YOUTUBE_API_KEY not set — copy .env.example to .env and add your key")

    async with httpx.AsyncClient(timeout=60) as client:
        channel_id = await resolve_channel_id(client, channel)

        # Get channel title and uploads playlist ID
        resp = await client.get(f"{BASE_URL}/channels", params={
            "part": "snippet,contentDetails",
            "id": channel_id,
            "key": YOUTUBE_API_KEY,
        })
        data = resp.json()
        ch_items = data.get("items", [])
        if not ch_items:
            raise HTTPException(404, "Channel not found")
        channel_title = ch_items[0]["snippet"]["title"]
        uploads_playlist_id = ch_items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

        # Paginate through uploads playlist to collect all video IDs
        video_ids: list[str] = []
        page_token = None
        while True:
            params = {
                "part": "contentDetails",
                "playlistId": uploads_playlist_id,
                "maxResults": 50,
                "key": YOUTUBE_API_KEY,
            }
            if page_token:
                params["pageToken"] = page_token
            resp = await client.get(f"{BASE_URL}/playlistItems", params=params)
            data = resp.json()
            for item in data.get("items", []):
                video_ids.append(item["contentDetails"]["videoId"])
            page_token = data.get("nextPageToken")
            if not page_token:
                break

        # Fetch video details in batches of 50
        videos = []
        for i in range(0, len(video_ids), 50):
            batch = video_ids[i : i + 50]
            resp = await client.get(f"{BASE_URL}/videos", params={
                "part": "snippet,contentDetails,statistics",
                "id": ",".join(batch),
                "key": YOUTUBE_API_KEY,
            })
            for item in resp.json().get("items", []):
                secs = parse_duration(item["contentDetails"]["duration"])
                videos.append({
                    "id": item["id"],
                    "title": item["snippet"]["title"],
                    "published_at": item["snippet"]["publishedAt"],
                    "thumbnail": item["snippet"]["thumbnails"].get("medium", {}).get("url", ""),
                    "duration_seconds": secs,
                    "duration_formatted": format_duration(secs),
                    "view_count": int(item["statistics"].get("viewCount", 0)),
                    "url": f"https://www.youtube.com/watch?v={item['id']}",
                })

    return {
        "channel_title": channel_title,
        "channel_id": channel_id,
        "total": len(videos),
        "videos": videos,
    }


app.mount("/", StaticFiles(directory="static", html=True), name="static")
