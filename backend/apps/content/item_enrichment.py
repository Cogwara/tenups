"""
On-demand live enrichment for individual Top 10 ranking item detail pages.
Pulls extended background context (Wikipedia summary, GitHub repository details,
or YouTube channel metadata) with short timeouts and caching so detail pages
stay fast and never fail if an upstream source is unreachable.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import quote

import httpx
from django.core.cache import cache

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "TENUPS-Editorial/2.0 (+https://tenups.vercel.app; editorial@tenups.com)",
    "Accept": "application/json",
}

CACHE_TTL_SECONDS = 60 * 60 * 6  # 6 hours


def _clean_lookup_title(raw_title: str) -> str:
    # Strip trailing parentheticals or rank prefixes that hurt exact Wikipedia lookups
    cleaned = re.sub(r"^\s*#?\d+[\.\):\-]\s*", "", raw_title or "").strip()
    cleaned = re.sub(r"\s*\([^)]{0,40}\)\s*$", "", cleaned).strip()
    return cleaned


def _fetch_github_details(source_url: str) -> dict[str, Any] | None:
    match = re.search(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", source_url)
    if not match:
        return None
    owner, repo = match.group(1), match.group(2).rstrip("/")
    try:
        with httpx.Client(timeout=4.0, headers=HEADERS, follow_redirects=True) as client:
            r = client.get(f"https://api.github.com/repos/{owner}/{repo}")
            if r.status_code != 200:
                return None
            d = r.json()
            topics = d.get("topics") or []
            license_name = (d.get("license") or {}).get("name") or ""
            homepage = (d.get("homepage") or "").strip()
            extra_facts = []
            if license_name:
                extra_facts.append(f"Open-Source License: {license_name}")
            if d.get("open_issues_count") is not None:
                extra_facts.append(f"Open Issues & PRs: {int(d['open_issues_count']):,}")
            if d.get("subscribers_count") is not None:
                extra_facts.append(f"Repository Watchers: {int(d['subscribers_count']):,}")
            if d.get("created_at"):
                extra_facts.append(f"First Released: {str(d['created_at'])[:10]}")
            if topics:
                extra_facts.append(f"Key Topics: {', '.join(topics[:6])}")

            return {
                "provider": "GitHub Live Repository Profile",
                "headline": d.get("language")
                and f"Open-source {d['language']} project by {owner}"
                or f"Open-source repository by {owner}",
                "extended_summary": (d.get("description") or "").strip(),
                "extra_facts": extra_facts,
                "reference_url": homepage if homepage.startswith("http") else d.get("html_url", source_url),
                "reference_label": "Official Project Website" if homepage.startswith("http") else "View on GitHub",
                "secondary_url": d.get("html_url", source_url),
                "secondary_label": "GitHub Repository",
                "topics": topics[:8],
            }
    except Exception as exc:
        logger.debug("GitHub enrichment skipped for %s: %s", source_url, exc)
        return None


def _fetch_wikipedia_details(title: str) -> dict[str, Any] | None:
    clean = _clean_lookup_title(title)
    if not clean or len(clean) < 2 or len(clean.split()) > 8:
        return None

    try:
        with httpx.Client(timeout=4.0, headers=HEADERS, follow_redirects=True) as client:
            # 1. Try direct REST summary first
            slug = quote(clean.replace(" ", "_"), safe="")
            resp = client.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}")
            data = resp.json() if resp.status_code == 200 else None

            # 2. If not found or disambiguation, try Wikipedia search for top match
            if not data or data.get("type") == "disambiguation" or not data.get("extract"):
                sr = client.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "list": "search",
                        "srsearch": clean,
                        "srlimit": 1,
                        "format": "json",
                    },
                )
                if sr.status_code == 200:
                    hits = sr.json().get("query", {}).get("search") or []
                    if hits:
                        best_title = hits[0].get("title", "")
                        if best_title:
                            best_slug = quote(best_title.replace(" ", "_"), safe="")
                            r2 = client.get(
                                f"https://en.wikipedia.org/api/rest_v1/page/summary/{best_slug}"
                            )
                            if r2.status_code == 200:
                                data = r2.json()

            if not data or data.get("type") == "disambiguation":
                return None

            extract = (data.get("extract") or "").strip()
            if len(extract) < 60:
                return None

            page_url = (data.get("content_urls") or {}).get("desktop", {}).get("page", "")
            orig_img = (data.get("originalimage") or {}).get("source", "")
            return {
                "provider": "Wikipedia Deep Background",
                "headline": (data.get("description") or "").strip(),
                "extended_summary": extract[:1400],
                "extra_facts": [],
                "reference_url": page_url,
                "reference_label": "Read Full Wikipedia Entry",
                "secondary_url": "",
                "secondary_label": "",
                "fallback_image": orig_img,
                "topics": [],
            }
    except Exception as exc:
        logger.debug("Wikipedia enrichment skipped for %s: %s", title, exc)
        return None


def get_item_enrichment(item, article) -> dict[str, Any]:
    """Return cached enriched details for a RankingItem."""
    cache_key = f"tenups:item_enrich:v1:{item.id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    source_url = (item.source or "").strip()
    stats = item.supporting_stats or {}
    is_youtube = bool(
        stats.get("youtube_video_id")
        or "youtube.com" in source_url
        or "youtu.be" in source_url
    )

    result: dict[str, Any] = {
        "provider": "",
        "headline": "",
        "extended_summary": "",
        "extra_facts": [],
        "reference_url": source_url,
        "reference_label": f"Visit {item.source_name or 'Primary Source'}" if source_url else "",
        "secondary_url": "",
        "secondary_label": "",
        "fallback_image": "",
        "topics": [],
    }

    if "github.com/" in source_url:
        gh = _fetch_github_details(source_url)
        if gh:
            result.update(gh)
    elif not is_youtube:
        # News headlines (e.g. RSS stories) usually have 9+ words — skip noisy Wiki lookups for headlines
        wiki = _fetch_wikipedia_details(item.title)
        if wiki:
            result.update(wiki)

    cache.set(cache_key, result, CACHE_TTL_SECONDS)
    return result
