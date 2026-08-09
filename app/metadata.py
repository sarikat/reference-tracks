import re

import httpx

OEMBED = {
    "spotify": "https://open.spotify.com/oembed?url={url}",
    "youtube": "https://www.youtube.com/oembed?url={url}&format=json",
}


def detect_source(url: str) -> str:
    u = url.lower()
    if "spotify.com" in u or "spotify.link" in u:
        return "spotify"
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    raise ValueError(f"Unsupported URL: {url}")


def fetch_metadata(url: str) -> dict:
    source = detect_source(url)
    resp = httpx.get(
        OEMBED[source].format(url=url), timeout=10.0, follow_redirects=True
    )
    resp.raise_for_status()
    data = resp.json()
    return {
        "source": source,
        "url": url,
        "title": data.get("title", ""),
        "artist": data.get("author_name", ""),
        "thumbnail": data.get("thumbnail_url", ""),
    }


def _spotify_id(url: str) -> str:
    m = re.search(r"/track/([A-Za-z0-9]+)", url)
    return m.group(1) if m else ""


def _youtube_id(url: str) -> str:
    m = re.search(r"[?&]v=([A-Za-z0-9_-]+)", url)
    if m:
        return m.group(1)
    m = re.search(r"youtu\.be/([A-Za-z0-9_-]+)", url)
    return m.group(1) if m else ""


def embed_url(source: str, url: str) -> str:
    if source == "spotify":
        return f"https://open.spotify.com/embed/track/{_spotify_id(url)}"
    if source == "youtube":
        return f"https://www.youtube.com/embed/{_youtube_id(url)}"
    return ""
