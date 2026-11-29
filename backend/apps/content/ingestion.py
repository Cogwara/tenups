"""
TENUPS Live Internet Data Ingestion Engine.

Pulls verified, live data from reliable public APIs and official RSS/Atom feeds
(World Bank Open Data, GitHub API, Spaceflight News API, BBC News/Sport RSS,
Premium Times Nigeria RSS, TechCabal RSS, Wikimedia/Wikipedia REST API, or
admin-supplied RSS feeds), structures the Top 10 items (10 down to 1) with
verifiable stats and source URLs, and saves/publishes them directly as TENUPS
Top 10 articles.
"""

from __future__ import annotations

import html
import ipaddress
import logging
import re
import socket
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urlparse, urlunparse

import httpx
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.analytics.services import log_audit
from apps.content.models import (
    Article,
    ArticleSection,
    ArticleSource,
    Category,
    RankingItem,
    Tag,
)
from apps.content.services import calculate_reading_time, create_revision

logger = logging.getLogger(__name__)

HTTP_HEADERS = {
    "User-Agent": "TENUPS-Editorial-Bot/1.0 (+https://tenups.vercel.app; editorial@tenups.com)",
    "Accept": "application/json, application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}

CATEGORY_DEFAULT_IMAGES = {
    "world": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1400&q=80",
    "africa": "https://images.unsplash.com/photo-1516026672322-bc52d61a55d5?auto=format&fit=crop&w=1400&q=80",
    "nigeria": "https://images.unsplash.com/photo-1618828665011-0abd973f7bb8?auto=format&fit=crop&w=1400&q=80",
    "technology": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1400&q=80",
    "business": "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1400&q=80",
    "entertainment": "https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1400&q=80",
    "sports": "https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1400&q=80",
    "science": "https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?auto=format&fit=crop&w=1400&q=80",
    "history": "https://images.unsplash.com/photo-1539650116574-8efeb43e2750?auto=format&fit=crop&w=1400&q=80",
    "lifestyle": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1400&q=80",
}


@dataclass(frozen=True)
class LiveSourceSpec:
    key: str
    name: str
    provider: str
    category_slug: str
    description: str
    source_url: str
    default_featured: bool = False


LIVE_SOURCES: dict[str, LiveSourceSpec] = {
    "worldbank_africa_gdp": LiveSourceSpec(
        key="worldbank_africa_gdp",
        name="Top 10 Largest Economies in Africa (GDP)",
        provider="World Bank Open Data API",
        category_slug="africa",
        description="Pulls the latest official GDP (current US$) figures for major African economies directly from the World Bank API.",
        source_url="https://data.worldbank.org/indicator/NY.GDP.MKTP.CD",
        default_featured=True,
    ),
    "nigeria_premium_times": LiveSourceSpec(
        key="nigeria_premium_times",
        name="Top 10 Breaking Stories Shaping Nigeria Today",
        provider="Premium Times Nigeria RSS",
        category_slug="nigeria",
        description="Pulls the latest verified Nigerian national, economic, and policy stories from Premium Times.",
        source_url="https://www.premiumtimesng.com/feed",
    ),
    "africa_techcabal": LiveSourceSpec(
        key="africa_techcabal",
        name="Top 10 African Tech & Startup Stories Right Now",
        provider="TechCabal RSS Feed",
        category_slug="technology",
        description="Pulls live African startup, fintech, and innovation coverage from TechCabal.",
        source_url="https://techcabal.com/feed/",
    ),
    "github_top_ai": LiveSourceSpec(
        key="github_top_ai",
        name="Top 10 Most Starred AI Open-Source Projects",
        provider="GitHub Public API",
        category_slug="technology",
        description="Pulls the top 10 artificial intelligence repositories worldwide ranked by live GitHub stars.",
        source_url="https://github.com/topics/artificial-intelligence",
    ),
    "worldbank_world_gdp": LiveSourceSpec(
        key="worldbank_world_gdp",
        name="Top 10 Largest Economies in the World (GDP)",
        provider="World Bank Open Data API",
        category_slug="world",
        description="Pulls official latest global GDP figures (current US$) from the World Bank Open Data API.",
        source_url="https://data.worldbank.org/indicator/NY.GDP.MKTP.CD",
    ),
    "worldbank_africa_internet": LiveSourceSpec(
        key="worldbank_africa_internet",
        name="Top 10 Most Connected African Countries (Internet Access)",
        provider="World Bank Open Data API",
        category_slug="africa",
        description="Ranks African countries by percentage of individuals using the internet using official World Bank data.",
        source_url="https://data.worldbank.org/indicator/IT.NET.USER.ZS",
    ),
    "spaceflight_news": LiveSourceSpec(
        key="spaceflight_news",
        name="Top 10 Space & Science Stories Right Now",
        provider="Spaceflight News API (NASA/ESA/SpaceNews)",
        category_slug="science",
        description="Pulls live space exploration and science articles with verified photography and citations.",
        source_url="https://spaceflightnewsapi.net/",
    ),
    "bbc_business_news": LiveSourceSpec(
        key="bbc_business_news",
        name="Top 10 Global Business & Money Stories Right Now",
        provider="BBC Business Official RSS",
        category_slug="business",
        description="Pulls top global business, markets, and economy headlines from BBC News.",
        source_url="https://www.bbc.com/news/business",
    ),
    "bbc_football_news": LiveSourceSpec(
        key="bbc_football_news",
        name="Top 10 Trending Football Stories Right Now",
        provider="BBC Sport Football Official RSS",
        category_slug="sports",
        description="Pulls live international football stories and match reports from BBC Sport.",
        source_url="https://www.bbc.com/sport/football",
    ),
    "bbc_entertainment_news": LiveSourceSpec(
        key="bbc_entertainment_news",
        name="Top 10 Entertainment & Culture Stories Right Now",
        provider="BBC Entertainment & Arts Official RSS",
        category_slug="entertainment",
        description="Pulls top music, film, TV, and cultural stories from BBC Entertainment.",
        source_url="https://www.bbc.com/news/entertainment_and_arts",
    ),
}

# Curated fast front-page pack when admin clicks "Pull Front Page Pack"
FRONT_PAGE_PACK_KEYS = [
    "worldbank_africa_gdp",
    "nigeria_premium_times",
    "github_top_ai",
    "spaceflight_news",
    "bbc_business_news",
    "bbc_football_news",
]


def list_live_sources() -> list[dict[str, Any]]:
    return [
        {
            "key": s.key,
            "name": s.name,
            "provider": s.provider,
            "category_slug": s.category_slug,
            "description": s.description,
            "source_url": s.source_url,
            "default_featured": s.default_featured,
        }
        for s in LIVE_SOURCES.values()
    ]


def _upgrade_image_url(raw_url: str) -> str:
    """
    Upgrade low-resolution RSS/API thumbnails to crisp HD images:
    - Unescape HTML entities (&amp; -> &)
    - BBC ichef.bbci.co.uk: /240/, /320/, /480/, /624/ -> /1024/
    - WordPress / Jetpack CDN (i0/i1/i2.wp.com): strip downscaling fit/resize/w query params
    - WordPress filename thumbnails (-300x200.jpg) -> original full-size URL
    - GitHub avatars: ensure s=640
    """
    if not raw_url:
        return ""
    url = html.unescape(raw_url).strip()
    if not url.startswith(("http://", "https://")):
        return ""

    # 1. BBC iChef HD upgrade (240px -> 1024px)
    if "ichef.bbci.co.uk" in url:
        url = re.sub(r"/(?:240|320|400|480|624|640)/", "/1024/", url)
        url = re.sub(r"/news/\d+/", "/news/1024/", url)

    # 2. WordPress Jetpack CDN (i0.wp.com, etc.) — strip downscaling query params
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if re.match(r"^i\d\.wp\.com$", host):
        kept = [
            (k, v)
            for k, v in parse_qsl(parsed.query, keep_blank_values=True)
            if k.lower() not in ("fit", "resize", "w", "h", "quality")
        ]
        url = urlunparse(parsed._replace(query=urlencode(kept)))

    # 3. Strip WordPress -300x200 thumbnail suffix on standard WP hosts
    url = re.sub(r"-\d{2,4}x\d{2,4}(?=\.(?:jpg|jpeg|png|webp)(?:\?|$))", "", url, flags=re.IGNORECASE)

    # 4. Wikimedia / Wikipedia thumbnails -> 1024px
    if "upload.wikimedia.org" in url and "/thumb/" in url:
        url = re.sub(r"/\d+px-", "/1024px-", url)

    # 5. GitHub avatars -> 640px
    if "avatars.githubusercontent.com" in url and "s=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}s=640"

    return url


def _clean_html(raw: str, max_len: int = 420) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rsplit(" ", 1)[0] + "…"
    return text


def _format_usd(val: float) -> str:
    if val >= 1e12:
        return f"${val / 1e12:.2f} Trillion"
    if val >= 1e9:
        return f"${val / 1e9:.2f} Billion"
    if val >= 1e6:
        return f"${val / 1e6:.2f} Million"
    return f"${val:,.0f}"


def _validate_public_http_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("URL must be a valid public http:// or https:// address.")
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "0.0.0.0", "::1") or host.endswith(".local"):
        raise ValueError("Private/local network URLs are not allowed.")
    try:
        ip = socket.gethostbyname(host)
        ip_obj = ipaddress.ip_address(ip)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            raise ValueError("Private IP ranges are not permitted.")
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve hostname '{host}'.") from exc
    return url.strip()


def _http_get(url: str, timeout: float = 12.0) -> httpx.Response:
    with httpx.Client(timeout=timeout, follow_redirects=True, headers=HTTP_HEADERS) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return resp


# ==================== INDIVIDUAL LIVE FETCHERS ====================


def _fetch_worldbank_indicator(
    countries: str,
    indicator: str,
    title: str,
    slug_base: str,
    category_slug: str,
    value_formatter,
    unit_label: str,
    criteria: str,
    tags: list[str],
) -> dict[str, Any]:
    url = (
        f"https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}"
        "?format=json&mrv=1&per_page=100"
    )
    resp = _http_get(url)
    payload = resp.json()
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and payload[1] else []

    valid = [r for r in rows if r.get("value") is not None]
    valid.sort(key=lambda r: float(r["value"]), reverse=True)
    top10 = valid[:10]
    if not top10:
        raise RuntimeError(f"World Bank returned no values for indicator {indicator}.")

    items = []
    sources = []
    for idx, row in enumerate(top10, start=1):
        country_name = row["country"]["value"]
        iso2 = (row["country"].get("id") or "").lower()
        iso = row.get("countryiso3code") or row["country"]["id"]
        val = float(row["value"])
        year = row.get("date", "Latest")
        formatted = value_formatter(val)
        wb_country_url = f"https://data.worldbank.org/indicator/{indicator}?locations={iso2.upper()}"
        flag_img = f"https://flagcdn.com/w1280/{iso2}.png" if len(iso2) == 2 else ""
        items.append(
            {
                "number": idx,
                "title": country_name,
                "subtitle": f"{formatted} ({year} World Bank Data)",
                "description": (
                    f"{country_name} ranks #{idx} with an official World Bank figure of {formatted} "
                    f"({unit_label}, latest reported year: {year}). Data pulled live from the World Bank "
                    "Open Data API for transparent, verifiable ranking."
                ),
                "key_facts": [
                    f"Official figure: {formatted} ({year})",
                    f"World Bank Indicator: {indicator}",
                    f"ISO-3 Country Code: {iso}",
                ],
                "supporting_stats": {
                    unit_label: formatted,
                    "Data Year": str(year),
                    "Rank": f"#{idx}",
                },
                "source_name": "World Bank Open Data",
                "source": wb_country_url,
                "image": flag_img,
            }
        )
        if idx <= 5:
            sources.append(
                {
                    "title": f"World Bank Data — {country_name} ({year})",
                    "publisher": "The World Bank",
                    "url": wb_country_url,
                }
            )

    sources.insert(
        0,
        {
            "title": f"World Bank Open Data Indicator ({indicator})",
            "publisher": "The World Bank",
            "url": f"https://data.worldbank.org/indicator/{indicator}",
        },
    )

    leader = top10[0]["country"]["value"]
    leader_val = value_formatter(float(top10[0]["value"]))
    return {
        "title": title,
        "slug": slug_base,
        "subtitle": f"Live ranking pulled from the World Bank Open Data API — led by {leader} ({leader_val}).",
        "category_slug": category_slug,
        "introduction": (
            f"Compiled directly from the World Bank Open Data API ({indicator}), this live Top 10 ranking "
            f"highlights the leading nations based on the most recent verified national statistics. "
            f"At #1 sits {leader} with {leader_val}."
        ),
        "conclusion": (
            f"All figures in this TENUPS edition were pulled live from the World Bank Open Data API on "
            f"{date.today().isoformat()}. Click any entry's Verify Source link to inspect the full historical series."
        ),
        "ranking_criteria": criteria,
        "featured_image": CATEGORY_DEFAULT_IMAGES.get(category_slug, ""),
        "featured_image_credit": "Data: World Bank Open Data API | Cover: Unsplash",
        "tags": tags,
        "items": items,
        "sources": sources,
    }


def _fetch_github_top_ai() -> dict[str, Any]:
    url = "https://api.github.com/search/repositories?q=topic:artificial-intelligence&sort=stars&order=desc&per_page=10"
    resp = _http_get(url)
    repos = resp.json().get("items", [])[:10]
    if not repos:
        raise RuntimeError("GitHub API returned no repositories.")

    items = []
    sources = []
    for idx, repo in enumerate(repos, start=1):
        full_name = repo.get("full_name", "Unknown Repo")
        stars = int(repo.get("stargazers_count", 0))
        forks = int(repo.get("forks_count", 0))
        lang = repo.get("language") or "Multi-language"
        desc = repo.get("description") or "Open-source artificial intelligence repository on GitHub."
        html_url = repo.get("html_url", "https://github.com")
        avatar = _upgrade_image_url((repo.get("owner") or {}).get("avatar_url", ""))
        items.append(
            {
                "number": idx,
                "title": full_name,
                "subtitle": f"{stars:,} GitHub Stars • {lang}",
                "description": f"{desc} Currently tracked live with {stars:,} stars and {forks:,} forks on GitHub.",
                "key_facts": [
                    f"Live GitHub Stars: {stars:,}",
                    f"Community Forks: {forks:,}",
                    f"Primary Language: {lang}",
                ],
                "supporting_stats": {
                    "Stars": f"{stars:,}",
                    "Forks": f"{forks:,}",
                    "Language": lang,
                },
                "source_name": "GitHub",
                "source": html_url,
                "image": avatar,
            }
        )
        if idx <= 5:
            sources.append({"title": f"{full_name} Repository", "publisher": "GitHub", "url": html_url})

    return {
        "title": f"Top 10 Most Starred Artificial Intelligence Open-Source Projects ({date.today().year})",
        "slug": "top-10-most-starred-ai-open-source-projects-live",
        "subtitle": f"Live GitHub API ranking led by {repos[0]['full_name']} with {repos[0]['stargazers_count']:,} stars.",
        "category_slug": "technology",
        "introduction": (
            "Open-source software powers modern artificial intelligence. This live Top 10 ranking pulls real-time "
            "repository star counts, community forks, and project descriptions directly from the GitHub API."
        ),
        "conclusion": (
            f"Data retrieved live from GitHub on {date.today().isoformat()}. Star counts reflect real-time "
            "developer adoption across the global open-source AI ecosystem."
        ),
        "ranking_criteria": "Ranked strictly in descending order of live GitHub stargazers_count under topic:artificial-intelligence.",
        "featured_image": CATEGORY_DEFAULT_IMAGES["technology"],
        "featured_image_credit": "Data: GitHub Public API | Cover: Unsplash",
        "tags": ["Technology", "AI", "Open Source", "GitHub"],
        "items": items,
        "sources": sources,
    }


def _fetch_spaceflight_news() -> dict[str, Any]:
    url = "https://api.spaceflightnewsapi.net/v4/articles/?limit=10"
    resp = _http_get(url)
    articles = resp.json().get("results", [])[:10]
    if not articles:
        raise RuntimeError("Spaceflight News API returned no articles.")

    items = []
    sources = []
    for idx, entry in enumerate(articles, start=1):
        title = entry.get("title", f"Space Story #{idx}")
        site = entry.get("news_site", "Spaceflight News")
        link = entry.get("url", "https://spaceflightnewsapi.net/")
        img = entry.get("image_url", "")
        summary = _clean_html(entry.get("summary", ""), 420) or "Live space exploration update."
        pub = (entry.get("published_at") or "")[:10]
        items.append(
            {
                "number": idx,
                "title": title[:250],
                "subtitle": f"Reported by {site} • {pub}",
                "description": summary,
                "key_facts": [
                    f"Original Publisher: {site}",
                    f"Published Date: {pub or date.today().isoformat()}",
                ],
                "supporting_stats": {"Source": site, "Published": pub or "Today"},
                "source_name": site,
                "source": link,
                "image": img,
            }
        )
        if idx <= 5:
            sources.append({"title": title[:220], "publisher": site, "url": link})

    lead_img = articles[0].get("image_url") or CATEGORY_DEFAULT_IMAGES["science"]
    return {
        "title": f"Top 10 Space & Science Discoveries Making Headlines ({date.today().strftime('%b %Y')})",
        "slug": "top-10-space-and-science-discoveries-live",
        "subtitle": "Live spaceflight, astronomy, and mission updates pulled directly from the Spaceflight News API.",
        "category_slug": "science",
        "introduction": (
            "From orbital launches to deep-space telescope findings, here are the 10 biggest space and science "
            "stories breaking right now — aggregated live from verified aerospace newsrooms."
        ),
        "conclusion": (
            f"Compiled live via the Spaceflight News API on {date.today().isoformat()}. Follow each story's "
            "verified source link for full mission coverage."
        ),
        "ranking_criteria": "Top 10 most recent verified aerospace and science dispatches from Spaceflight News API.",
        "featured_image": lead_img,
        "featured_image_credit": f"Cover via {articles[0].get('news_site', 'Spaceflight News API')}",
        "tags": ["Science", "Space", "NASA", "Discovery"],
        "items": items,
        "sources": sources,
    }


def _extract_rss_image(item_el: ET.Element, desc_raw: str) -> str:
    # Check media:content (often higher res than media:thumbnail) first, then media:thumbnail, then enclosure
    candidates = []
    for child in item_el:
        tag_lower = child.tag.lower()
        if tag_lower.endswith("content") and child.attrib.get("url", "").startswith("http"):
            candidates.insert(0, child.attrib["url"])
        elif tag_lower.endswith("thumbnail") and child.attrib.get("url", "").startswith("http"):
            candidates.append(child.attrib["url"])
        elif tag_lower.endswith("enclosure"):
            url = child.attrib.get("url", "")
            mime = child.attrib.get("type", "")
            if url.startswith("http") and ("image" in mime or url.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))):
                candidates.append(url)
    if candidates:
        return _upgrade_image_url(candidates[0])
    # Also inspect content:encoded if present
    for child in item_el:
        if child.tag.lower().endswith("encoded") and child.text:
            m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', child.text, re.IGNORECASE)
            if m:
                return _upgrade_image_url(m.group(1))
    match = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', desc_raw or "", re.IGNORECASE)
    return _upgrade_image_url(match.group(1)) if match else ""


def _fetch_rss_feed(
    feed_url: str,
    title: str,
    slug_base: str,
    category_slug: str,
    publisher_name: str,
    tags: list[str],
) -> dict[str, Any]:
    resp = _http_get(feed_url)
    root = ET.fromstring(resp.content)

    # Support both RSS 2.0 (<item>) and Atom (<entry>)
    raw_items = root.findall(".//item")
    is_atom = False
    if not raw_items:
        raw_items = root.findall(".//{http://www.w3.org/2005/Atom}entry")
        is_atom = True

    if not raw_items:
        raise RuntimeError(f"No RSS/Atom entries found at {feed_url}.")

    items = []
    sources = []
    first_img = ""
    for idx, el in enumerate(raw_items[:10], start=1):
        if is_atom:
            ns = "{http://www.w3.org/2005/Atom}"
            item_title = (el.findtext(f"{ns}title") or f"Story #{idx}").strip()
            link_el = el.find(f"{ns}link")
            link = (link_el.attrib.get("href", "") if link_el is not None else "") or feed_url
            desc_raw = el.findtext(f"{ns}summary") or el.findtext(f"{ns}content") or ""
            pub_date = (el.findtext(f"{ns}updated") or el.findtext(f"{ns}published") or "")[:16]
        else:
            item_title = (el.findtext("title") or f"Story #{idx}").strip()
            link = (el.findtext("link") or feed_url).strip()
            desc_raw = el.findtext("description") or ""
            pub_date = (el.findtext("pubDate") or "")[:22]

        clean_desc = _clean_html(desc_raw, 420) or f"Latest headline reported by {publisher_name}."
        img = _extract_rss_image(el, desc_raw)
        if img and not first_img:
            first_img = img

        items.append(
            {
                "number": idx,
                "title": html.unescape(item_title)[:250],
                "subtitle": f"{publisher_name} • {pub_date}" if pub_date else publisher_name,
                "description": clean_desc,
                "key_facts": [
                    f"Source Newsroom: {publisher_name}",
                    f"Retrieved Live: {date.today().isoformat()}",
                ],
                "supporting_stats": {"Source": publisher_name, "Position": f"#{idx}"},
                "source_name": publisher_name,
                "source": link,
                "image": img,
            }
        )
        if idx <= 5:
            sources.append({"title": html.unescape(item_title)[:220], "publisher": publisher_name, "url": link})

    return {
        "title": title,
        "slug": slug_base,
        "subtitle": f"Live Top {len(items)} briefing pulled directly from {publisher_name} on {date.today().strftime('%b %d, %Y')}.",
        "category_slug": category_slug,
        "introduction": (
            f"Stay ahead with the top {len(items)} breaking stories curated live from {publisher_name}. "
            "Every ranked entry links directly to the original reporting so you can read and verify in full."
        ),
        "conclusion": (
            f"This live TENUPS briefing was pulled from {publisher_name} on {date.today().isoformat()}. "
            "Refresh anytime from the TENUPS Admin Live Data Puller."
        ),
        "ranking_criteria": f"Top {len(items)} most prominent live stories published in {publisher_name}'s official syndication feed.",
        "featured_image": first_img or CATEGORY_DEFAULT_IMAGES.get(category_slug, ""),
        "featured_image_credit": f"Source: {publisher_name}",
        "tags": tags,
        "items": items,
        "sources": sources,
    }


def _fetch_wikipedia_topic(query: str, custom_title: str, category_slug: str) -> dict[str, Any]:
    search_url = (
        "https://en.wikipedia.org/w/api.php"
        f"?action=query&list=search&srsearch={quote(query)}&srlimit=10&format=json"
    )
    resp = _http_get(search_url)
    results = resp.json().get("query", {}).get("search", [])[:10]
    if not results:
        raise RuntimeError(f"Wikipedia returned no articles for '{query}'.")

    items = []
    sources = []
    first_img = ""
    with httpx.Client(timeout=10.0, follow_redirects=True, headers=HTTP_HEADERS) as client:
        for idx, hit in enumerate(results, start=1):
            page_title = hit.get("title", f"Topic #{idx}")
            encoded = quote(page_title.replace(" ", "_"))
            summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
            extract = _clean_html(hit.get("snippet", ""), 380)
            thumb = ""
            page_url = f"https://en.wikipedia.org/wiki/{encoded}"
            subtitle = "Wikipedia Encyclopedia Entry"
            try:
                s_resp = client.get(summary_url)
                if s_resp.status_code == 200:
                    s_data = s_resp.json()
                    extract = s_data.get("extract") or extract
                    subtitle = s_data.get("description") or subtitle
                    orig = (s_data.get("originalimage") or {}).get("source", "")
                    thumb = _upgrade_image_url(orig or (s_data.get("thumbnail") or {}).get("source", ""))
                    page_url = (s_data.get("content_urls") or {}).get("desktop", {}).get("page", page_url)
            except Exception:
                pass

            if thumb and not first_img:
                first_img = thumb

            items.append(
                {
                    "number": idx,
                    "title": page_title[:250],
                    "subtitle": subtitle[:240],
                    "description": extract[:600],
                    "key_facts": [
                        f"Wikipedia Verified Entry: {page_title}",
                        f"Accessed: {date.today().isoformat()}",
                    ],
                    "supporting_stats": {"Reference": "Wikipedia", "Rank": f"#{idx}"},
                    "source_name": "Wikipedia",
                    "source": page_url,
                    "image": thumb,
                }
            )
            if idx <= 5:
                sources.append({"title": page_title, "publisher": "Wikipedia", "url": page_url})

    final_title = custom_title.strip() or f"Top 10 {query.strip().title()} — Wikipedia Discovery Guide"
    return {
        "title": final_title,
        "slug": slugify(final_title)[:220] or f"top-10-{slugify(query)}",
        "subtitle": f"Researched Top {len(items)} discovery roundup pulled live from Wikipedia for '{query}'.",
        "category_slug": category_slug,
        "introduction": (
            f"Explore {len(items)} notable entries related to {query}, compiled live from Wikipedia's "
            "public knowledge API with verified summaries and reference links."
        ),
        "conclusion": (
            f"Compiled from Wikipedia REST API on {date.today().isoformat()}. Editors can further refine "
            "the ranking order and add commentary inside TENUPS Content Management."
        ),
        "ranking_criteria": f"Top {len(items)} most relevant Wikipedia articles matching '{query}'.",
        "featured_image": first_img or CATEGORY_DEFAULT_IMAGES.get(category_slug, ""),
        "featured_image_credit": "Text & Thumbnails via Wikipedia / Wikimedia Commons (CC BY-SA)",
        "tags": [category_slug.title(), "Discovery", "Wikipedia", query[:40]],
        "items": items,
        "sources": sources,
    }


def _fetch_by_source_key(source_key: str) -> dict[str, Any]:
    today_label = date.today().strftime("%b %Y")
    if source_key == "worldbank_africa_gdp":
        return _fetch_worldbank_indicator(
            countries="NGA;ZAF;EGY;DZA;ETH;MAR;KEN;AGO;GHA;TZA;CIV;COD;UGA;SEN;CMR;TUN;SDN;ZWE",
            indicator="NY.GDP.MKTP.CD",
            title=f"Top 10 Largest Economies in Africa ({today_label} World Bank Data)",
            slug_base="top-10-largest-economies-in-africa-live",
            category_slug="africa",
            value_formatter=_format_usd,
            unit_label="GDP (Current US$)",
            criteria="Ranked strictly by latest official nominal GDP (NY.GDP.MKTP.CD) published by the World Bank Open Data API.",
            tags=["Africa", "Economy", "Nigeria", "GDP", "World Bank"],
        )
    if source_key == "worldbank_world_gdp":
        return _fetch_worldbank_indicator(
            countries="USA;CHN;DEU;JPN;IND;GBR;FRA;ITA;BRA;CAN;RUS;MEX;AUS;KOR;ESP;IDN;NLD;SAU",
            indicator="NY.GDP.MKTP.CD",
            title=f"Top 10 Largest Economies in the World ({today_label} World Bank Data)",
            slug_base="top-10-largest-economies-in-the-world-live",
            category_slug="world",
            value_formatter=_format_usd,
            unit_label="GDP (Current US$)",
            criteria="Ranked strictly by latest official nominal GDP (NY.GDP.MKTP.CD) published by the World Bank Open Data API.",
            tags=["World", "Economy", "GDP", "Global", "World Bank"],
        )
    if source_key == "worldbank_africa_internet":
        return _fetch_worldbank_indicator(
            countries="NGA;ZAF;EGY;DZA;ETH;MAR;KEN;AGO;GHA;TZA;CIV;TUN;MUS;SYC;BWA;NAM;GAB;SEN;CPV",
            indicator="IT.NET.USER.ZS",
            title=f"Top 10 Most Connected African Countries by Internet Access ({today_label})",
            slug_base="top-10-most-connected-african-countries-live",
            category_slug="africa",
            value_formatter=lambda v: f"{v:.1f}% of population",
            unit_label="Internet Users",
            criteria="Ranked by latest World Bank indicator IT.NET.USER.ZS (% of individuals using the Internet).",
            tags=["Africa", "Internet", "Technology", "World Bank"],
        )
    if source_key == "github_top_ai":
        return _fetch_github_top_ai()
    if source_key == "spaceflight_news":
        return _fetch_spaceflight_news()
    if source_key == "nigeria_premium_times":
        return _fetch_rss_feed(
            feed_url="https://www.premiumtimesng.com/feed",
            title=f"Top 10 Stories Shaping Nigeria Today ({date.today().strftime('%b %d, %Y')})",
            slug_base="top-10-stories-shaping-nigeria-today",
            category_slug="nigeria",
            publisher_name="Premium Times Nigeria",
            tags=["Nigeria", "News", "Politics", "Economy"],
        )
    if source_key == "africa_techcabal":
        return _fetch_rss_feed(
            feed_url="https://techcabal.com/feed/",
            title=f"Top 10 African Tech & Startup Stories Right Now ({today_label})",
            slug_base="top-10-african-tech-and-startup-stories-live",
            category_slug="technology",
            publisher_name="TechCabal",
            tags=["Africa", "Technology", "Startups", "Fintech"],
        )
    if source_key == "bbc_business_news":
        return _fetch_rss_feed(
            feed_url="https://feeds.bbci.co.uk/news/business/rss.xml",
            title=f"Top 10 Global Business & Money Stories Right Now ({date.today().strftime('%b %d, %Y')})",
            slug_base="top-10-global-business-and-money-stories-live",
            category_slug="business",
            publisher_name="BBC Business",
            tags=["Business", "Markets", "Finance", "World"],
        )
    if source_key == "bbc_football_news":
        return _fetch_rss_feed(
            feed_url="https://feeds.bbci.co.uk/sport/football/rss.xml",
            title=f"Top 10 Trending Football Stories Right Now ({date.today().strftime('%b %d, %Y')})",
            slug_base="top-10-trending-football-stories-live",
            category_slug="sports",
            publisher_name="BBC Sport Football",
            tags=["Sports", "Football", "Trending"],
        )
    if source_key == "bbc_entertainment_news":
        return _fetch_rss_feed(
            feed_url="https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml",
            title=f"Top 10 Entertainment & Culture Stories Right Now ({date.today().strftime('%b %d, %Y')})",
            slug_base="top-10-entertainment-and-culture-stories-live",
            category_slug="entertainment",
            publisher_name="BBC Entertainment & Arts",
            tags=["Entertainment", "Culture", "Music", "Film"],
        )
    raise ValueError(f"Unknown live source key: {source_key}")


@transaction.atomic
def _persist_pulled_article(
    payload: dict[str, Any],
    user,
    publish_immediately: bool = True,
    set_featured: bool = False,
    request=None,
) -> Article:
    cat = (
        Category.objects.filter(slug=payload["category_slug"]).first()
        or Category.objects.first()
    )
    can_pub = bool(publish_immediately and user and user.can_publish())
    now = timezone.now()
    status_val = Article.STATUS_PUBLISHED if can_pub else Article.STATUS_UNDER_REVIEW

    if set_featured and can_pub:
        Article.objects.filter(is_featured=True).update(is_featured=False)

    article, _ = Article.objects.update_or_create(
        slug=payload["slug"],
        defaults={
            "title": payload["title"][:255],
            "subtitle": payload["subtitle"][:360],
            "article_type": Article.TYPE_TOP_10,
            "introduction": payload["introduction"],
            "conclusion": payload["conclusion"],
            "content": f"{payload['introduction']}\n\n{payload['conclusion']}",
            "ranking_criteria": payload["ranking_criteria"],
            "category": cat,
            "author": user if getattr(user, "is_authenticated", False) else None,
            "featured_image": payload.get("featured_image", ""),
            "featured_image_alt": payload["title"][:250],
            "featured_image_credit": payload.get("featured_image_credit", ""),
            "thumbnail": payload.get("featured_image", ""),
            "seo_title": f"{payload['title'][:148]} | TENUPS",
            "meta_description": payload["subtitle"][:300],
            "keywords": payload.get("tags", []),
            "status": status_val,
            "is_featured": bool(set_featured and can_pub),
            "is_editors_pick": True,
            "is_trending": True,
            "is_demo_content": False,
            "allow_reader_voting": True,
            "allow_comments": True,
            "approved_by": user if can_pub else None,
            "approved_at": now if can_pub else None,
            "published_at": now if can_pub else None,
        },
    )

    tag_objs = [
        Tag.objects.get_or_create(name=str(t).strip()[:80])[0]
        for t in payload.get("tags", [])
        if str(t).strip()
    ]
    article.tags.set(tag_objs)

    article.ranking_items.all().delete()
    for item in payload["items"]:
        RankingItem.objects.create(
            article=article,
            number=item["number"],
            title=item["title"][:255],
            subtitle=item.get("subtitle", "")[:255],
            image=item.get("image", "")[:600],
            image_alt=item["title"][:250],
            image_credit=item.get("source_name", ""),
            description=item["description"],
            key_facts=item.get("key_facts", []),
            supporting_stats=item.get("supporting_stats", {}),
            source_name=item.get("source_name", "")[:200],
            source=item.get("source", "")[:600],
            accessed_date=date.today(),
        )

    article.sources.all().delete()
    for src in payload.get("sources", []):
        ArticleSource.objects.create(
            article=article,
            title=src["title"][:255],
            publisher=src.get("publisher", "")[:200],
            url=src["url"][:600],
            accessed_date=date.today(),
            is_authoritative=True,
        )

    ArticleSection.objects.update_or_create(
        article=article,
        order=1,
        defaults={
            "heading": "Live Data Source & Ranking Methodology",
            "body": payload["ranking_criteria"],
        },
    )

    article.reading_time = calculate_reading_time(article)
    article.save(update_fields=["reading_time", "updated_at"])
    create_revision(article, user, f"Pulled live internet data ({payload['slug']})")
    log_audit(
        user,
        "live_data_pull",
        "Article",
        str(article.id),
        f"Pulled live Top 10: {article.title}",
        request=request,
    )
    return article


def pull_live_top10s(
    source_keys: list[str] | None = None,
    custom_rss_url: str = "",
    wikipedia_query: str = "",
    custom_title: str = "",
    category_slug: str = "world",
    publish_immediately: bool = True,
    set_featured: bool = True,
    user=None,
    request=None,
) -> dict[str, Any]:
    created_articles: list[Article] = []
    errors: list[dict[str, str]] = []

    if custom_rss_url:
        try:
            safe_url = _validate_public_http_url(custom_rss_url)
            host = urlparse(safe_url).hostname or "Custom RSS"
            title = custom_title.strip() or f"Top 10 Live Stories from {host}"
            payload = _fetch_rss_feed(
                feed_url=safe_url,
                title=title,
                slug_base=slugify(title)[:220] or f"top-10-{slugify(host)}",
                category_slug=category_slug or "world",
                publisher_name=host,
                tags=[category_slug.title(), "Live Feed", host],
            )
            art = _persist_pulled_article(
                payload, user, publish_immediately=publish_immediately, set_featured=set_featured, request=request
            )
            created_articles.append(art)
        except Exception as exc:
            logger.exception("Custom RSS pull failed: %s", exc)
            errors.append({"source": custom_rss_url, "error": str(exc)})
        return {"articles": created_articles, "errors": errors}

    if wikipedia_query:
        try:
            payload = _fetch_wikipedia_topic(
                query=wikipedia_query.strip(),
                custom_title=custom_title,
                category_slug=category_slug or "world",
            )
            art = _persist_pulled_article(
                payload, user, publish_immediately=publish_immediately, set_featured=set_featured, request=request
            )
            created_articles.append(art)
        except Exception as exc:
            logger.exception("Wikipedia live pull failed: %s", exc)
            errors.append({"source": wikipedia_query, "error": str(exc)})
        return {"articles": created_articles, "errors": errors}

    keys = source_keys or FRONT_PAGE_PACK_KEYS
    if "front_page_pack" in keys or "all" in keys:
        keys = FRONT_PAGE_PACK_KEYS if "front_page_pack" in keys else list(LIVE_SOURCES.keys())

    featured_assigned = False
    for key in keys:
        try:
            payload = _fetch_by_source_key(key)
            should_feature = bool(set_featured and not featured_assigned)
            art = _persist_pulled_article(
                payload,
                user,
                publish_immediately=publish_immediately,
                set_featured=should_feature,
                request=request,
            )
            if should_feature:
                featured_assigned = True
            created_articles.append(art)
        except Exception as exc:
            logger.warning("Live pull failed for %s: %s", key, exc)
            errors.append({"source": key, "error": str(exc)})

    return {"articles": created_articles, "errors": errors}
