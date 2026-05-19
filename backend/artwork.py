from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

import httpx


USER_AGENT = "MoodboardMedia/1.0 (local portfolio demo)"
TIMEOUT = httpx.Timeout(5.0, connect=2.0)

_artwork_cache: dict[str, str | None] = {}


async def attach_artwork(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    async with httpx.AsyncClient(headers=headers, timeout=TIMEOUT, follow_redirects=True) as client:
        tasks = [_cached_artwork(client, item) for item in items]
        artwork_urls = await asyncio.gather(*tasks, return_exceptions=True)

    enriched: list[dict[str, Any]] = []
    for item, artwork in zip(items, artwork_urls):
        safe_artwork = artwork if isinstance(artwork, str) else None
        enriched.append(
            {
                "id": str(item["id"]),
                "type": item["type"],
                "title": item["title"],
                "artwork": safe_artwork,
            }
        )

    return enriched


async def _cached_artwork(client: httpx.AsyncClient, item: dict[str, Any]) -> str | None:
    cache_key = str(item["id"])
    if cache_key in _artwork_cache:
        return _artwork_cache[cache_key]

    artwork = await _lookup_artwork(client, item)
    _artwork_cache[cache_key] = artwork
    return artwork


async def _lookup_artwork(client: httpx.AsyncClient, item: dict[str, Any]) -> str | None:
    media_type = item.get("type")

    if media_type == "book":
        return await _open_library_cover(client, item) or await _wikimedia_thumbnail(
            client,
            f"{item['title']} {item.get('creator', '')} book cover",
        )

    if media_type == "song":
        return await _musicbrainz_cover(client, item) or await _wikimedia_thumbnail(
            client,
            f"{item['title']} {item.get('creator', '')} song album cover",
        )

    if media_type == "film":
        return await _wikipedia_summary_thumbnail(
            client,
            item["title"],
        ) or await _wikipedia_summary_thumbnail(
            client,
            f"{item['title']} (film)",
        ) or await _wikimedia_thumbnail(
            client,
            f'"{item["title"]}" film poster',
        )

    if media_type == "poem":
        return await _wikipedia_summary_thumbnail(
            client,
            item["title"],
        ) or await _wikimedia_thumbnail(
            client,
            f'"{item["title"]}" {item.get("creator", "")} poem',
        )

    return None


async def _open_library_cover(client: httpx.AsyncClient, item: dict[str, Any]) -> str | None:
    searches = [
        {"title": item["title"], "author": item.get("creator", ""), "limit": 1},
        {"title": item["title"], "limit": 1},
    ]

    for params in searches:
        try:
            response = await client.get("https://openlibrary.org/search.json", params=params)
            response.raise_for_status()
            docs = response.json().get("docs", [])
        except (httpx.HTTPError, ValueError):
            continue

        for doc in docs:
            cover_id = doc.get("cover_i")
            if cover_id:
                return f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"

    return None


async def _musicbrainz_cover(client: httpx.AsyncClient, item: dict[str, Any]) -> str | None:
    title = _quote_for_musicbrainz(item["title"])
    creator = _quote_for_musicbrainz(item.get("creator", ""))
    query = f'recording:"{title}" AND artist:"{creator}"'

    try:
        response = await client.get(
            "https://musicbrainz.org/ws/2/recording/",
            params={"query": query, "fmt": "json", "limit": 5},
        )
        response.raise_for_status()
        recordings = response.json().get("recordings", [])
    except (httpx.HTTPError, ValueError):
        return None

    release_group_ids: list[str] = []
    for recording in recordings:
        for release in recording.get("releases", []):
            release_group = release.get("release-group") or {}
            release_group_id = release_group.get("id")
            if release_group_id and release_group_id not in release_group_ids:
                release_group_ids.append(release_group_id)

    for release_group_id in release_group_ids[:3]:
        cover = await _cover_art_archive_image(client, release_group_id)
        if cover:
            return cover

    return None


async def _cover_art_archive_image(client: httpx.AsyncClient, release_group_id: str) -> str | None:
    try:
        response = await client.get(f"https://coverartarchive.org/release-group/{release_group_id}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        images = response.json().get("images", [])
    except (httpx.HTTPError, ValueError):
        return None

    for image in images:
        if image.get("front") and image.get("image"):
            thumbnails = image.get("thumbnails") or {}
            return _prefer_https(thumbnails.get("large") or image["image"])

    if images:
        thumbnails = images[0].get("thumbnails") or {}
        return _prefer_https(thumbnails.get("large") or images[0].get("image"))

    return None


async def _wikipedia_summary_thumbnail(client: httpx.AsyncClient, title: str) -> str | None:
    page = quote(title.replace(" ", "_"), safe="")

    try:
        response = await client.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{page}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError):
        return None

    thumbnail = payload.get("thumbnail") or {}
    original = payload.get("originalimage") or {}
    return thumbnail.get("source") or original.get("source")


async def _wikimedia_thumbnail(client: httpx.AsyncClient, search: str) -> str | None:
    try:
        response = await client.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "formatversion": 2,
                "generator": "search",
                "gsrsearch": search,
                "gsrlimit": 5,
                "prop": "pageimages",
                "pithumbsize": 900,
                "redirects": 1,
            },
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", [])
    except (httpx.HTTPError, ValueError):
        return None

    sorted_pages = sorted(pages, key=lambda page: page.get("index", 999))
    for page in sorted_pages:
        thumbnail = page.get("thumbnail") or {}
        source = thumbnail.get("source")
        if source:
            return source

    return None


def _quote_for_musicbrainz(value: str) -> str:
    return value.replace('"', "")


def _prefer_https(url: str | None) -> str | None:
    if not url:
        return None
    return url.replace("http://", "https://", 1)
