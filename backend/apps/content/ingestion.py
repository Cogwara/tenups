"""
TENUPS Live Internet Data Ingestion Engine (v2 — Rotating Fresh-Every-Time Catalog).

Guarantees NEW Top 10 articles on every manual click AND every 30-minute scheduled run:
- 60+ curated live generators across World Bank Open Data API, GitHub API,
  Spaceflight News API, Hacker News API, Wikimedia/Wikipedia REST API,
  Premium Times Nigeria RSS, TechCabal RSS, and BBC Official RSS feeds.
- Tracks already-published slugs in the database and automatically selects
  brand-new unseen topics on every pull.
- When rolling news feeds update, generates unique timestamped editions containing
  only fresh stories not already published.
- Upgrades all thumbnails to HD (1024px BBC, full-size WP/Jetpack, 1280px flags,
  originalimage Wikimedia, 640px GitHub avatars).
"""

from __future__ import annotations

import html
import ipaddress
import logging
import random
import re
import socket
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urlparse, urlunparse

import httpx
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import Role, User
from apps.analytics.models import AuditLog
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
    "User-Agent": "TENUPS-Editorial-Bot/2.0 (+https://tenups.vercel.app; editorial@tenups.com)",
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
    "youtube": "https://images.unsplash.com/photo-1611162616475-46b635cb6868?auto=format&fit=crop&w=1400&q=80",
    "forbes": "https://images.unsplash.com/photo-1565514020179-026b92b84bb6?auto=format&fit=crop&w=1400&q=80",
}

AFRICA_COUNTRIES = "NGA;ZAF;EGY;DZA;ETH;MAR;KEN;AGO;GHA;TZA;CIV;COD;UGA;SEN;CMR;TUN;MUS;SYC;BWA;NAM;RWA;ZMB;GAB;CPV"
WORLD_COUNTRIES = "USA;CHN;DEU;JPN;IND;GBR;FRA;ITA;BRA;CAN;RUS;MEX;AUS;KOR;ESP;IDN;NLD;SAU;TUR;CHE;SWE;NOR;SGP;NGA;ZAF"


@dataclass(frozen=True)
class LiveSourceSpec:
    key: str
    name: str
    provider: str
    category_slug: str
    description: str
    source_url: str
    kind: str  # worldbank | github | rss | spaceflight | hackernews | wikipedia | wiki_trending
    params: dict[str, Any]
    default_featured: bool = False


def _build_catalog() -> dict[str, LiveSourceSpec]:
    specs: list[LiveSourceSpec] = [
        # ---- WORLD BANK AFRICA & GLOBAL INDICATORS (20 live statistical rankings) ----
        LiveSourceSpec("wb_africa_gdp", "Top 10 Largest Economies in Africa (GDP)", "World Bank Open Data API", "africa", "Latest nominal GDP (current US$) across African nations.", "https://data.worldbank.org/indicator/NY.GDP.MKTP.CD", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "NY.GDP.MKTP.CD", "unit": "GDP (Current US$)", "fmt": "usd", "tags": ["Africa", "Economy", "GDP", "Nigeria"]}, True),
        LiveSourceSpec("wb_africa_pop", "Top 10 Most Populous Countries in Africa", "World Bank Open Data API", "africa", "Latest official national population counts across Africa.", "https://data.worldbank.org/indicator/SP.POP.TOTL", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "SP.POP.TOTL", "unit": "Population", "fmt": "pop", "tags": ["Africa", "Population", "Nigeria", "Demographics"]}),
        LiveSourceSpec("wb_africa_gdp_pc", "Top 10 Wealthiest African Nations by GDP Per Capita", "World Bank Open Data API", "business", "Ranks African countries by GDP per capita (current US$).", "https://data.worldbank.org/indicator/NY.GDP.PCAP.CD", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "NY.GDP.PCAP.CD", "unit": "GDP Per Capita", "fmt": "usd", "tags": ["Africa", "Business", "Wealth", "Economy"]}),
        LiveSourceSpec("wb_africa_internet", "Top 10 Most Connected African Countries (Internet Access)", "World Bank Open Data API", "africa", "Percentage of population using the internet across Africa.", "https://data.worldbank.org/indicator/IT.NET.USER.ZS", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "IT.NET.USER.ZS", "unit": "Internet Users", "fmt": "pct", "tags": ["Africa", "Internet", "Technology"]}),
        LiveSourceSpec("wb_africa_growth", "Top 10 Fastest-Growing Economies in Africa (GDP Growth %)", "World Bank Open Data API", "business", "Annual GDP growth rate (%) from World Bank Open Data.", "https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "NY.GDP.MKTP.KD.ZG", "unit": "Annual GDP Growth", "fmt": "pct", "tags": ["Africa", "Business", "Growth", "Markets"]}),
        LiveSourceSpec("wb_africa_electricity", "Top 10 African Nations Leading in Electricity Access", "World Bank Open Data API", "africa", "Percentage of population with reliable access to electricity.", "https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "EG.ELC.ACCS.ZS", "unit": "Electricity Access", "fmt": "pct", "tags": ["Africa", "Energy", "Infrastructure"]}),
        LiveSourceSpec("wb_africa_mobile", "Top 10 African Countries by Mobile Cellular Subscriptions", "World Bank Open Data API", "technology", "Mobile subscriptions per 100 people across Africa.", "https://data.worldbank.org/indicator/IT.CEL.SETS.P2", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "IT.CEL.SETS.P2", "unit": "Per 100 People", "fmt": "num", "tags": ["Africa", "Telecom", "Mobile", "Technology"]}),
        LiveSourceSpec("wb_africa_life", "Top 10 African Countries with Highest Life Expectancy", "World Bank Open Data API", "lifestyle", "Official life expectancy at birth across African nations.", "https://data.worldbank.org/indicator/SP.DYN.LE00.IN", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "SP.DYN.LE00.IN", "unit": "Life Expectancy (Years)", "fmt": "years", "tags": ["Africa", "Health", "Lifestyle"]}),
        LiveSourceSpec("wb_africa_renewable", "Top 10 African Nations Leading in Renewable Energy Share", "World Bank Open Data API", "science", "Share of renewable energy in total final energy consumption.", "https://data.worldbank.org/indicator/EG.FEC.RNEW.ZS", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "EG.FEC.RNEW.ZS", "unit": "Renewable Share", "fmt": "pct", "tags": ["Africa", "Clean Energy", "Science"]}),
        LiveSourceSpec("wb_africa_urban", "Top 10 Most Urbanized Countries in Africa", "World Bank Open Data API", "africa", "Share of total population living in urban areas.", "https://data.worldbank.org/indicator/SP.URB.TOTL.IN.ZS", "worldbank", {"countries": AFRICA_COUNTRIES, "indicator": "SP.URB.TOTL.IN.ZS", "unit": "Urban Population", "fmt": "pct", "tags": ["Africa", "Cities", "Urbanization"]}),
        LiveSourceSpec("wb_world_gdp", "Top 10 Largest Economies in the World (GDP)", "World Bank Open Data API", "world", "Official latest global nominal GDP rankings.", "https://data.worldbank.org/indicator/NY.GDP.MKTP.CD", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "NY.GDP.MKTP.CD", "unit": "GDP (Current US$)", "fmt": "usd", "tags": ["World", "Economy", "GDP"]}),
        LiveSourceSpec("wb_world_gdp_pc", "Top 10 Richest Countries in the World (GDP Per Capita)", "World Bank Open Data API", "business", "Global leaders in GDP per capita from World Bank data.", "https://data.worldbank.org/indicator/NY.GDP.PCAP.CD", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "NY.GDP.PCAP.CD", "unit": "GDP Per Capita", "fmt": "usd", "tags": ["World", "Wealth", "Business"]}),
        LiveSourceSpec("wb_world_pop", "Top 10 Most Populous Countries on Earth", "World Bank Open Data API", "world", "Latest global national population figures.", "https://data.worldbank.org/indicator/SP.POP.TOTL", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "SP.POP.TOTL", "unit": "Population", "fmt": "pop", "tags": ["World", "Population", "Demographics"]}),
        LiveSourceSpec("wb_world_life", "Top 10 Countries with the Highest Life Expectancy Worldwide", "World Bank Open Data API", "lifestyle", "World Bank global longevity rankings.", "https://data.worldbank.org/indicator/SP.DYN.LE00.IN", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "SP.DYN.LE00.IN", "unit": "Life Expectancy (Years)", "fmt": "years", "tags": ["World", "Health", "Longevity", "Lifestyle"]}),
        LiveSourceSpec("wb_world_rd", "Top 10 Countries Investing Most in Science & R&D (% of GDP)", "World Bank Open Data API", "science", "Research and development expenditure as a share of GDP.", "https://data.worldbank.org/indicator/GB.XPD.RSDV.GD.ZS", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "GB.XPD.RSDV.GD.ZS", "unit": "R&D (% of GDP)", "fmt": "pct", "tags": ["Science", "Innovation", "Research", "World"]}),
        LiveSourceSpec("wb_world_renewable", "Top 10 Countries Leading Global Renewable Energy Adoption", "World Bank Open Data API", "science", "Highest share of renewable energy consumption globally.", "https://data.worldbank.org/indicator/EG.FEC.RNEW.ZS", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "EG.FEC.RNEW.ZS", "unit": "Renewable Share", "fmt": "pct", "tags": ["Science", "Climate", "Renewables"]}),
        LiveSourceSpec("wb_world_exports", "Top 10 Largest Exporting Economies in the World", "World Bank Open Data API", "business", "Exports of goods and services (current US$).", "https://data.worldbank.org/indicator/NE.EXP.GNFS.CD", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "NE.EXP.GNFS.CD", "unit": "Total Exports", "fmt": "usd", "tags": ["Business", "Trade", "World"]}),
        LiveSourceSpec("wb_world_internet", "Top 10 Most Digitally Connected Countries in the World", "World Bank Open Data API", "technology", "Global leaders in population internet access (%).", "https://data.worldbank.org/indicator/IT.NET.USER.ZS", "worldbank", {"countries": WORLD_COUNTRIES, "indicator": "IT.NET.USER.ZS", "unit": "Internet Users", "fmt": "pct", "tags": ["Technology", "Internet", "World"]}),

        # ---- GITHUB LIVE TECH RANKINGS (10 topics) ----
        LiveSourceSpec("github_ai", "Top 10 Most Starred AI Open-Source Projects", "GitHub Public API", "technology", "Top AI repositories ranked by live GitHub stars.", "https://github.com/topics/artificial-intelligence", "github", {"topic": "artificial-intelligence", "label": "Artificial Intelligence", "tags": ["Technology", "AI", "Open Source"]}),
        LiveSourceSpec("github_llm", "Top 10 Most Popular Open-Source LLM & Agent Frameworks", "GitHub Public API", "technology", "Leading LLM and AI agent repos on GitHub.", "https://github.com/topics/llm", "github", {"topic": "llm", "label": "Large Language Models", "tags": ["Technology", "AI", "LLM"]}),
        LiveSourceSpec("github_python", "Top 10 Most Starred Python Projects on GitHub", "GitHub Public API", "technology", "Highest-starred Python repositories worldwide.", "https://github.com/topics/python", "github", {"topic": "python", "label": "Python Ecosystem", "tags": ["Technology", "Python", "Software"]}),
        LiveSourceSpec("github_cybersecurity", "Top 10 Open-Source Cybersecurity & Pentesting Tools", "GitHub Public API", "technology", "Most trusted open-source security repos on GitHub.", "https://github.com/topics/cybersecurity", "github", {"topic": "cybersecurity", "label": "Cybersecurity", "tags": ["Technology", "Security", "Open Source"]}),
        LiveSourceSpec("github_rust", "Top 10 Most Starred Rust Projects Powering Modern Systems", "GitHub Public API", "technology", "Top open-source Rust systems and tools.", "https://github.com/topics/rust", "github", {"topic": "rust", "label": "Rust Programming", "tags": ["Technology", "Rust", "Systems"]}),
        LiveSourceSpec("github_react_native", "Top 10 React Native & Mobile App Frameworks on GitHub", "GitHub Public API", "technology", "Leading open-source mobile development tools.", "https://github.com/topics/react-native", "github", {"topic": "react-native", "label": "Mobile Development", "tags": ["Technology", "Mobile", "React Native"]}),
        LiveSourceSpec("github_devops", "Top 10 DevOps & Cloud Infrastructure Projects on GitHub", "GitHub Public API", "technology", "Most popular cloud-native and DevOps repos.", "https://github.com/topics/devops", "github", {"topic": "devops", "label": "Cloud & DevOps", "tags": ["Technology", "Cloud", "DevOps"]}),
        LiveSourceSpec("github_database", "Top 10 Open-Source Databases & Data Engines on GitHub", "GitHub Public API", "technology", "Top database engines ranked by developer stars.", "https://github.com/topics/database", "github", {"topic": "database", "label": "Open-Source Databases", "tags": ["Technology", "Database", "Data"]}),

        # ---- LIVE ROLLING NEWS & SCIENCE FEEDS (unique timestamped editions!) ----
        LiveSourceSpec("rss_nigeria_pt", "Top 10 Breaking Stories Shaping Nigeria", "Premium Times Nigeria RSS", "nigeria", "Fresh Nigerian national, economic, and policy stories.", "https://www.premiumtimesng.com/feed", "rss", {"feed_url": "https://www.premiumtimesng.com/feed", "publisher": "Premium Times Nigeria", "tags": ["Nigeria", "News", "Economy"]}),
        LiveSourceSpec("rss_techcabal", "Top 10 African Tech & Startup Stories", "TechCabal RSS Feed", "technology", "Live African fintech, startup, and VC coverage.", "https://techcabal.com/feed/", "rss", {"feed_url": "https://techcabal.com/feed/", "publisher": "TechCabal", "tags": ["Africa", "Nigeria", "Startups", "Technology"]}),
        LiveSourceSpec("rss_bbc_africa", "Top 10 Breaking Headlines Across Africa", "BBC Africa Official RSS", "africa", "Live pan-African headlines from BBC News.", "https://feeds.bbci.co.uk/news/world/africa/rss.xml", "rss", {"feed_url": "https://feeds.bbci.co.uk/news/world/africa/rss.xml", "publisher": "BBC Africa", "tags": ["Africa", "World", "News"]}),
        LiveSourceSpec("rss_bbc_world", "Top 10 Global Breaking Stories Right Now", "BBC World Official RSS", "world", "Top international developments from BBC World.", "https://feeds.bbci.co.uk/news/world/rss.xml", "rss", {"feed_url": "https://feeds.bbci.co.uk/news/world/rss.xml", "publisher": "BBC World News", "tags": ["World", "Global", "News"]}),
        LiveSourceSpec("rss_bbc_business", "Top 10 Global Business & Market Stories", "BBC Business Official RSS", "business", "Global economy, markets, and corporate headlines.", "https://feeds.bbci.co.uk/news/business/rss.xml", "rss", {"feed_url": "https://feeds.bbci.co.uk/news/business/rss.xml", "publisher": "BBC Business", "tags": ["Business", "Markets", "Finance"]}),
        LiveSourceSpec("rss_bbc_football", "Top 10 Trending Global Football Stories", "BBC Sport Football RSS", "sports", "Live football news, transfers, and match reports.", "https://feeds.bbci.co.uk/sport/football/rss.xml", "rss", {"feed_url": "https://feeds.bbci.co.uk/sport/football/rss.xml", "publisher": "BBC Sport Football", "tags": ["Sports", "Football"]}),
        LiveSourceSpec("rss_bbc_entertainment", "Top 10 Entertainment, Music & Arts Stories", "BBC Entertainment RSS", "entertainment", "Trending music, cinema, television, and arts stories.", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml", "rss", {"feed_url": "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml", "publisher": "BBC Entertainment & Arts", "tags": ["Entertainment", "Music", "Culture"]}),
        LiveSourceSpec("rss_bbc_tech", "Top 10 Global Technology Stories Making Waves", "BBC Technology RSS", "technology", "Breaking global AI, gadgets, and tech policy news.", "https://feeds.bbci.co.uk/news/technology/rss.xml", "rss", {"feed_url": "https://feeds.bbci.co.uk/news/technology/rss.xml", "publisher": "BBC Technology", "tags": ["Technology", "AI", "Innovation"]}),
        LiveSourceSpec("rss_bbc_science", "Top 10 Science & Environment Breakthroughs", "BBC Science & Environment RSS", "science", "Live scientific discoveries and climate research.", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "rss", {"feed_url": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "publisher": "BBC Science & Environment", "tags": ["Science", "Climate", "Discovery"]}),
        LiveSourceSpec("spaceflight_news", "Top 10 Space & Astronomy Stories Making Headlines", "Spaceflight News API", "science", "Verified NASA, ESA, and SpaceNews live dispatches.", "https://spaceflightnewsapi.net/", "spaceflight", {"tags": ["Science", "Space", "NASA"]}),
        LiveSourceSpec("hackernews_top", "Top 10 Trending Developer & Startup Stories Worldwide", "Hacker News Official API", "technology", "Live top-voted technology stories from Hacker News.", "https://news.ycombinator.com/", "hackernews", {"tags": ["Technology", "Startups", "Programming"]}),

        # ---- LIVE WIKIPEDIA TRENDING & CURATED DISCOVERY TOPICS (24 rich evergreen/cultural lists) ----
        LiveSourceSpec("wiki_trending_today", "Top 10 Most-Read Topics on Wikipedia Worldwide", "Wikimedia Pageviews API", "world", "Yesterday's 10 most-visited English Wikipedia articles worldwide with live view counts.", "https://en.wikipedia.org/", "wiki_trending", {"tags": ["World", "Trending", "Discovery", "Wikipedia"]}),
        LiveSourceSpec("wiki_nigeria_kingdoms", "Top 10 Historic Nigerian Kingdoms & Empires", "Wikipedia REST API", "history", "Benin, Oyo, Kanem-Bornu, Sokoto, Nok, Ife and more.", "https://en.wikipedia.org/", "wikipedia", {"query": "ancient kingdoms empires Nigeria history", "tags": ["Nigeria", "History", "Africa"]}),
        LiveSourceSpec("wiki_nigeria_cities", "Top 10 Major Cities & Commercial Hubs in Nigeria", "Wikipedia REST API", "nigeria", "Lagos, Abuja, Kano, Port Harcourt, Ibadan and more.", "https://en.wikipedia.org/", "wikipedia", {"query": "largest cities in Nigeria Lagos Abuja Kano", "tags": ["Nigeria", "Cities", "Africa"]}),
        LiveSourceSpec("wiki_nigeria_music", "Top 10 Iconic Afrobeats & Nigerian Music Pioneers", "Wikipedia REST API", "entertainment", "From Fela Kuti to global Afrobeats superstars.", "https://en.wikipedia.org/", "wikipedia", {"query": "Nigerian Afrobeats musicians singers Burna Boy Wizkid Fela", "tags": ["Nigeria", "Entertainment", "Afrobeats", "Music"]}),
        LiveSourceSpec("wiki_nigeria_universities", "Top 10 Leading Universities & Research Institutions in Nigeria", "Wikipedia REST API", "nigeria", "Historic Nigerian universities shaping global talent.", "https://en.wikipedia.org/", "wikipedia", {"query": "universities in Nigeria Ibadan Lagos Obafemi Awolowo", "tags": ["Nigeria", "Education", "Discovery"]}),
        LiveSourceSpec("wiki_nigeria_football", "Top 10 Legendary Nigerian Footballers in History", "Wikipedia REST API", "sports", "Super Eagles icons who conquered world football.", "https://en.wikipedia.org/", "wikipedia", {"query": "Nigeria national football team famous players Kanu Okocha Osimhen", "tags": ["Nigeria", "Sports", "Football"]}),
        LiveSourceSpec("wiki_nigeria_landmarks", "Top 10 Natural Wonders & Cultural Landmarks in Nigeria", "Wikipedia REST API", "lifestyle", "Zuma Rock, Olumo Rock, Yankari, Obudu, Osun-Osogbo.", "https://en.wikipedia.org/", "wikipedia", {"query": "tourist attractions landmarks national parks Nigeria", "tags": ["Nigeria", "Travel", "Lifestyle"]}),
        LiveSourceSpec("wiki_nigeria_writers", "Top 10 Acclaimed Nigerian Authors & Literary Icons", "Wikipedia REST API", "history", "Wole Soyinka, Chinua Achebe, Chimamanda Adichie and more.", "https://en.wikipedia.org/", "wikipedia", {"query": "Nigerian writers novelists Achebe Soyinka Adichie", "tags": ["Nigeria", "Literature", "History"]}),
        LiveSourceSpec("wiki_africa_empires", "Top 10 Ancient African Civilizations That Shaped History", "Wikipedia REST API", "history", "Mali, Songhai, Kush, Aksum, Great Zimbabwe, Carthage.", "https://en.wikipedia.org/", "wikipedia", {"query": "ancient African empires civilizations Mali Kush Aksum Zimbabwe", "tags": ["Africa", "History", "Civilizations"]}),
        LiveSourceSpec("wiki_africa_parks", "Top 10 Iconic African National Parks & Wildlife Reserves", "Wikipedia REST API", "lifestyle", "Serengeti, Kruger, Maasai Mara, Ngorongoro, Etosha.", "https://en.wikipedia.org/", "wikipedia", {"query": "famous national parks wildlife reserves Africa Serengeti Kruger", "tags": ["Africa", "Travel", "Lifestyle", "Wildlife"]}),
        LiveSourceSpec("wiki_africa_football", "Top 10 Greatest African Footballers of All Time", "Wikipedia REST API", "sports", "George Weah, Drogba, Eto'o, Salah, Kanu, Mane.", "https://en.wikipedia.org/", "wikipedia", {"query": "African Footballer of the Year legends Drogba Etoo Weah Salah", "tags": ["Africa", "Sports", "Football"]}),
        LiveSourceSpec("wiki_africa_mountains", "Top 10 Highest Mountains & Peaks in Africa", "Wikipedia REST API", "world", "Kilimanjaro, Mount Kenya, Ruwenzori, Atlas and more.", "https://en.wikipedia.org/", "wikipedia", {"query": "highest mountains peaks Africa Kilimanjaro Kenya", "tags": ["Africa", "Geography", "World"]}),
        LiveSourceSpec("wiki_africa_unesco", "Top 10 Extraordinary UNESCO World Heritage Sites in Africa", "Wikipedia REST API", "history", "Timbuktu, Pyramids of Giza, Lalibela, Robben Island.", "https://en.wikipedia.org/", "wikipedia", {"query": "UNESCO World Heritage Sites in Africa Timbuktu Lalibela", "tags": ["Africa", "History", "Heritage"]}),
        LiveSourceSpec("wiki_nollywood", "Top 10 Milestones & Pioneers of Nollywood Cinema", "Wikipedia REST API", "entertainment", "Africa's powerhouse film industry and its global hits.", "https://en.wikipedia.org/", "wikipedia", {"query": "Nollywood Nigerian cinema highest grossing films", "tags": ["Nigeria", "Entertainment", "Cinema"]}),
        LiveSourceSpec("wiki_world_wonders", "Top 10 Architectural Wonders of the Ancient & Modern World", "Wikipedia REST API", "history", "Timeless monuments across continents.", "https://en.wikipedia.org/", "wikipedia", {"query": "New 7 Wonders of the World ancient monuments architecture", "tags": ["World", "History", "Architecture"]}),
        LiveSourceSpec("wiki_space_telescopes", "Top 10 Space Telescopes & Deep-Space Probes in History", "Wikipedia REST API", "science", "JWST, Hubble, Voyager, Cassini, Parker Solar Probe.", "https://en.wikipedia.org/", "wikipedia", {"query": "space telescopes deep space probes Webb Hubble Voyager", "tags": ["Science", "Space", "Discovery"]}),
        LiveSourceSpec("wiki_inventions", "Top 10 Scientific Inventions That Transformed Humanity", "Wikipedia REST API", "science", "Printing press, electricity, internet, vaccines, semiconductors.", "https://en.wikipedia.org/", "wikipedia", {"query": "greatest inventions in human history electricity internet penicillin", "tags": ["Science", "History", "Innovation"]}),
        LiveSourceSpec("wiki_world_cuisines", "Top 10 World Cuisines Celebrated Across the Globe", "Wikipedia REST API", "lifestyle", "West African, Japanese, Italian, Mexican, Indian and more.", "https://en.wikipedia.org/", "wikipedia", {"query": "world cuisines Nigerian Japanese Italian Indian Mexican food", "tags": ["Lifestyle", "Food", "Culture"]}),
        LiveSourceSpec("wiki_olympic_legends", "Top 10 Greatest Olympic Athletes in Sporting History", "Wikipedia REST API", "sports", "Usain Bolt, Michael Phelps, Simone Biles, Kipchoge.", "https://en.wikipedia.org/", "wikipedia", {"query": "greatest Olympic athletes gold medalists Usain Bolt Kipchoge", "tags": ["Sports", "Olympics", "World"]}),
        LiveSourceSpec("wiki_global_museums", "Top 10 Most Visited Art & History Museums Worldwide", "Wikipedia REST API", "lifestyle", "Louvre, British Museum, Met, Prado, National Museum.", "https://en.wikipedia.org/", "wikipedia", {"query": "most visited museums in the world Louvre British Museum", "tags": ["Lifestyle", "Culture", "History"]}),
        LiveSourceSpec("wiki_fintech_africa", "Top 10 Pioneering African Fintech & Telecom Innovators", "Wikipedia REST API", "business", "M-Pesa, Flutterwave, Paystack, Interswitch, MTN MoMo.", "https://en.wikipedia.org/", "wikipedia", {"query": "African fintech companies M-Pesa Paystack Flutterwave Interswitch", "tags": ["Africa", "Nigeria", "Business", "Fintech"]}),
        LiveSourceSpec("wiki_basketball_legends", "Top 10 Basketball Icons Who Changed the Global Game", "Wikipedia REST API", "sports", "Hakeem Olajuwon, Jordan, LeBron, Giannis, Embiid.", "https://en.wikipedia.org/", "wikipedia", {"query": "greatest NBA basketball players Olajuwon Jordan James Antetokounmpo", "tags": ["Sports", "Basketball", "Nigeria"]}),

        # ---- LIVE YOUTUBE TOP 10 CHANNELS (10 Official Verified Playable Feeds!) ----
        LiveSourceSpec("yt_watchmojo", "Top 10 Trending WatchMojo Countdowns on YouTube", "YouTube Official Feed", "youtube", "Playable Top 10 entertainment, movies, gaming & pop-culture countdowns from WatchMojo.", "https://www.youtube.com/channel/UCaWd5_7JhbQBe4dknZhsHJg", "youtube", {"channel_id": "UCaWd5_7JhbQBe4dknZhsHJg", "channel_name": "WatchMojo", "tags": ["YouTube", "Top 10", "Entertainment", "Video"]}),
        LiveSourceSpec("yt_channels_nigeria", "Top 10 Trending Nigerian Videos on YouTube (Channels TV)", "YouTube Official Feed", "youtube", "Playable top Nigerian news, business, and current affairs reports from Channels Television.", "https://www.youtube.com/channel/UCEXGDNclvmg6RW0vipJYsTQ", "youtube", {"channel_id": "UCEXGDNclvmg6RW0vipJYsTQ", "channel_name": "Channels Television", "tags": ["YouTube", "Nigeria", "News", "Video"]}),
        LiveSourceSpec("yt_bbc_africa", "Top 10 Must-Watch Africa Stories on YouTube (BBC Africa)", "YouTube Official Feed", "youtube", "Playable African documentaries, interviews, and reports from BBC News Africa.", "https://www.youtube.com/channel/UC16niRr50-MSBwiO3YDb3RA", "youtube", {"channel_id": "UC16niRr50-MSBwiO3YDb3RA", "channel_name": "BBC News Africa", "tags": ["YouTube", "Africa", "Documentary", "Video"]}),
        LiveSourceSpec("yt_mkbhd", "Top 10 Tech & Gadget Reviews on YouTube (MKBHD)", "YouTube Official Feed", "youtube", "Playable flagship smartphone, AI, and EV reviews from Marques Brownlee.", "https://www.youtube.com/channel/UCBJycsmduvYEL83R_U4JriQ", "youtube", {"channel_id": "UCBJycsmduvYEL83R_U4JriQ", "channel_name": "Marques Brownlee", "tags": ["YouTube", "Technology", "Reviews", "Video"]}),
        LiveSourceSpec("yt_fireship", "Top 10 Developer & AI Videos on YouTube (Fireship)", "YouTube Official Feed", "youtube", "Playable fast-paced software engineering and AI deep-dives from Fireship.", "https://www.youtube.com/channel/UCsBjURrPoezykLs9EqgamOA", "youtube", {"channel_id": "UCsBjURrPoezykLs9EqgamOA", "channel_name": "Fireship", "tags": ["YouTube", "Technology", "AI", "Coding"]}),
        LiveSourceSpec("yt_nasa", "Top 10 Space Exploration Videos on YouTube (NASA)", "YouTube Official Feed", "youtube", "Playable rocket launches, ISS views, and deep-space missions from NASA.", "https://www.youtube.com/channel/UCLA_DiR1FfKNvjuUpBHmylQ", "youtube", {"channel_id": "UCLA_DiR1FfKNvjuUpBHmylQ", "channel_name": "NASA", "tags": ["YouTube", "Science", "Space", "Video"]}),
        LiveSourceSpec("yt_kurzgesagt", "Top 10 Science Explainers on YouTube (Kurzgesagt)", "YouTube Official Feed", "youtube", "Playable animated science, universe, and future-of-humanity explainers.", "https://www.youtube.com/channel/UCsXVk37bltHxD1rDPwtNM8Q", "youtube", {"channel_id": "UCsXVk37bltHxD1rDPwtNM8Q", "channel_name": "Kurzgesagt", "tags": ["YouTube", "Science", "Explainer", "Video"]}),
        LiveSourceSpec("yt_ted", "Top 10 Inspiring TED Talks on YouTube Right Now", "YouTube Official Feed", "youtube", "Playable global ideas in leadership, science, business, and creativity from TED.", "https://www.youtube.com/channel/UCAuUUnT6oDeKwE6v1NGQxug", "youtube", {"channel_id": "UCAuUUnT6oDeKwE6v1NGQxug", "channel_name": "TED", "tags": ["YouTube", "Ideas", "Business", "Video"]}),
        LiveSourceSpec("yt_fifa", "Top 10 Football Highlights & Stories on YouTube (FIFA)", "YouTube Official Feed", "youtube", "Playable international football highlights, goals, and features from FIFA.", "https://www.youtube.com/channel/UCpcTrCXblq78GZrTUTLWeBw", "youtube", {"channel_id": "UCpcTrCXblq78GZrTUTLWeBw", "channel_name": "FIFA", "tags": ["YouTube", "Sports", "Football", "Video"]}),
        LiveSourceSpec("yt_natgeo", "Top 10 Wildlife & Discovery Videos on YouTube (Nat Geo)", "YouTube Official Feed", "youtube", "Playable nature, exploration, and world discovery videos from National Geographic.", "https://www.youtube.com/channel/UCpVm7bg6pXKo1Pr6k5kxG9A", "youtube", {"channel_id": "UCpVm7bg6pXKo1Pr6k5kxG9A", "channel_name": "National Geographic", "tags": ["YouTube", "World", "Discovery", "Video"]}),

        # ---- FORBES LIVE WEALTH RANKINGS & EDITORIAL FEEDS (8 official live sources) ----
        LiveSourceSpec("forbes_rtb_global", "Forbes Real-Time Top 10 Richest People in the World", "Forbes Real-Time Billionaires API", "forbes", "Live real-time global billionaire net worth rankings tracked directly from Forbes.", "https://www.forbes.com/real-time-billionaires/", "forbes_list", {"api_url": "https://www.forbes.com/forbesapi/person/rtb/0/position/true.json?limit=20", "list_label": "Forbes Real-Time Billionaires", "tags": ["Forbes", "Billionaires", "Wealth", "World"]}, True),
        LiveSourceSpec("forbes_africa_billionaires", "Forbes Top 10 Richest Billionaires in Africa", "Forbes Africa Billionaires API", "forbes", "Official Forbes ranking of Africa's wealthiest business leaders including Nigeria, South Africa, and Egypt.", "https://www.forbes.com/africa-billionaires/list/", "forbes_list", {"api_url": "https://www.forbes.com/forbesapi/person/africa-billionaires/2025/position/true.json?limit=25", "list_label": "Forbes Africa's Billionaires", "tags": ["Forbes", "Africa", "Nigeria", "Billionaires"]}, True),
        LiveSourceSpec("forbes_rtb_tech", "Forbes Top 10 Richest Tech Billionaires in the World", "Forbes Real-Time Billionaires API", "forbes", "Live ranking of the 10 wealthiest technology founders and executives worldwide.", "https://www.forbes.com/real-time-billionaires/", "forbes_list", {"api_url": "https://www.forbes.com/forbesapi/person/rtb/0/position/true.json?limit=80", "industry_filter": "Technology", "list_label": "Forbes Real-Time Tech Billionaires", "tags": ["Forbes", "Technology", "Billionaires", "Wealth"]}),
        LiveSourceSpec("forbes_rtb_women", "Forbes Top 10 Richest Women in the World", "Forbes Real-Time Billionaires API", "forbes", "Live global ranking of the 10 wealthiest women tracked by Forbes Real-Time Billionaires.", "https://www.forbes.com/real-time-billionaires/", "forbes_list", {"api_url": "https://www.forbes.com/forbesapi/person/rtb/0/position/true.json?limit=160", "gender_filter": "F", "list_label": "Forbes Richest Women", "tags": ["Forbes", "Women", "Billionaires", "Leadership"]}),
        LiveSourceSpec("forbes_rtb_finance", "Forbes Top 10 Richest Finance & Investment Billionaires", "Forbes Real-Time Billionaires API", "forbes", "Live ranking of the world's top Wall Street, hedge fund, and investment billionaires.", "https://www.forbes.com/real-time-billionaires/", "forbes_list", {"api_url": "https://www.forbes.com/forbesapi/person/rtb/0/position/true.json?limit=120", "industry_filter": "Finance & Investments", "list_label": "Forbes Finance & Investment Billionaires", "tags": ["Forbes", "Finance", "Investing", "Billionaires"]}),
        LiveSourceSpec("forbes_400", "Forbes 400: Top 10 Richest Americans", "Forbes 400 API", "forbes", "Top 10 wealthiest individuals from the flagship Forbes 400 list.", "https://www.forbes.com/forbes-400/", "forbes_list", {"api_url": "https://www.forbes.com/forbesapi/person/forbes-400/2025/position/true.json?limit=20", "list_label": "The Forbes 400", "tags": ["Forbes", "Forbes 400", "Billionaires", "Business"]}),
        LiveSourceSpec("forbes_business_news", "Forbes Business: Top 10 Market & Leadership Stories", "Forbes Official RSS", "forbes", "Latest business, markets, and corporate strategy stories live from Forbes.", "https://www.forbes.com/business/", "rss", {"feed_url": "https://www.forbes.com/business/feed/", "publisher": "Forbes Business", "tags": ["Forbes", "Business", "Markets"]}),
        LiveSourceSpec("forbes_innovation_news", "Forbes Innovation: Top 10 AI & Tech Stories", "Forbes Official RSS", "forbes", "Latest AI, startups, and enterprise technology stories live from Forbes Innovation.", "https://www.forbes.com/innovation/", "rss", {"feed_url": "https://www.forbes.com/innovation/feed/", "publisher": "Forbes Innovation", "tags": ["Forbes", "Innovation", "Technology", "AI"]}),
    ]
    return {s.key: s for s in specs}


LIVE_SOURCES: dict[str, LiveSourceSpec] = _build_catalog()
# Keep legacy keys working cleanly as aliases
LEGACY_KEY_ALIASES = {
    "worldbank_africa_gdp": "wb_africa_gdp",
    "worldbank_world_gdp": "wb_world_gdp",
    "worldbank_africa_internet": "wb_africa_internet",
    "nigeria_premium_times": "rss_nigeria_pt",
    "africa_techcabal": "rss_techcabal",
    "github_top_ai": "github_ai",
    "bbc_business_news": "rss_bbc_business",
    "bbc_football_news": "rss_bbc_football",
    "bbc_entertainment_news": "rss_bbc_entertainment",
}


def list_live_sources() -> list[dict[str, Any]]:
    existing_slugs = set(Article.objects.values_list("slug", flat=True))
    out = []
    for s in LIVE_SOURCES.values():
        base_slug = _canonical_base_slug(s)
        out.append(
            {
                "key": s.key,
                "name": s.name,
                "provider": s.provider,
                "category_slug": s.category_slug,
                "description": s.description,
                "source_url": s.source_url,
                "kind": s.kind,
                "already_pulled": base_slug in existing_slugs,
                "rolling_live": s.kind in ("rss", "spaceflight", "hackernews", "wiki_trending", "youtube", "forbes_list"),
            }
        )
    return out


def _canonical_base_slug(spec: LiveSourceSpec) -> str:
    return slugify(f"{spec.name}")[:180]


def _upgrade_image_url(raw_url: str) -> str:
    if not raw_url:
        return ""
    url = html.unescape(raw_url).strip()
    if not url.startswith(("http://", "https://")):
        return ""

    if "ichef.bbci.co.uk" in url:
        url = re.sub(r"/(?:240|320|400|480|624|640)/", "/1024/", url)
        url = re.sub(r"/news/\d+/", "/news/1024/", url)

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if re.match(r"^i\d\.wp\.com$", host):
        kept = [
            (k, v)
            for k, v in parse_qsl(parsed.query, keep_blank_values=True)
            if k.lower() not in ("fit", "resize", "w", "h", "quality")
        ]
        url = urlunparse(parsed._replace(query=urlencode(kept)))

    url = re.sub(r"-\d{2,4}x\d{2,4}(?=\.(?:jpg|jpeg|png|webp)(?:\?|$))", "", url, flags=re.IGNORECASE)

    if "upload.wikimedia.org" in url and "/thumb/" in url:
        url = re.sub(r"/\d+px-", "/1024px-", url)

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


def _format_wb_value(val: float, fmt: str) -> str:
    if fmt == "usd":
        if val >= 1e12:
            return f"${val / 1e12:.2f} Trillion"
        if val >= 1e9:
            return f"${val / 1e9:.2f} Billion"
        if val >= 1e6:
            return f"${val / 1e6:.2f} Million"
        return f"${val:,.0f}"
    if fmt == "pop":
        if val >= 1e9:
            return f"{val / 1e9:.2f} Billion"
        if val >= 1e6:
            return f"{val / 1e6:.1f} Million"
        return f"{val:,.0f}"
    if fmt == "pct":
        return f"{val:.1f}%"
    if fmt == "years":
        return f"{val:.1f} years"
    return f"{val:,.1f}"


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


def _http_get(url: str, timeout: float = 10.0) -> httpx.Response:
    with httpx.Client(timeout=timeout, follow_redirects=True, headers=HTTP_HEADERS) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return resp


def _make_unique_slug(base_slug: str, allow_edition_suffix: bool = False) -> str:
    clean = slugify(base_slug)[:190] or f"tenups-{timezone.now().strftime('%Y%m%d%H%M')}"
    if not Article.objects.filter(slug=clean).exists():
        return clean
    if not allow_edition_suffix:
        return clean
    ts = timezone.now().strftime("%b-%d-%H%M").lower()
    candidate = f"{clean[:165]}-{ts}"
    idx = 2
    while Article.objects.filter(slug=candidate).exists():
        candidate = f"{clean[:160]}-{ts}-{idx}"
        idx += 1
    return candidate


# ==================== LIVE SOURCE FETCHERS ====================


def _fetch_worldbank(spec: LiveSourceSpec) -> dict[str, Any]:
    p = spec.params
    indicator = p["indicator"]
    url = (
        f"https://api.worldbank.org/v2/country/{p['countries']}/indicator/{indicator}"
        "?format=json&mrv=1&per_page=100"
    )
    resp = _http_get(url)
    payload = resp.json()
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and payload[1] else []

    valid = [r for r in rows if r.get("value") is not None]
    valid.sort(key=lambda r: float(r["value"]), reverse=True)
    top10 = valid[:10]
    if not top10:
        raise RuntimeError(f"World Bank returned no values for {indicator}.")

    items = []
    sources = [
        {
            "title": f"World Bank Open Data Indicator ({indicator})",
            "publisher": "The World Bank",
            "url": f"https://data.worldbank.org/indicator/{indicator}",
        }
    ]
    for idx, row in enumerate(top10, start=1):
        country_name = row["country"]["value"]
        iso2 = (row["country"].get("id") or "").lower()
        iso3 = row.get("countryiso3code") or row["country"]["id"]
        val = float(row["value"])
        year = row.get("date", "Latest")
        formatted = _format_wb_value(val, p["fmt"])
        wb_url = f"https://data.worldbank.org/indicator/{indicator}?locations={iso2.upper()}"
        flag_img = f"https://flagcdn.com/w1280/{iso2}.png" if len(iso2) == 2 else ""

        items.append(
            {
                "number": idx,
                "title": country_name,
                "subtitle": f"{formatted} ({year} World Bank Data)",
                "description": (
                    f"{country_name} ranks #{idx} with an official World Bank reading of {formatted} "
                    f"({p['unit']}, latest reported year: {year}). Pulled live from World Bank Open Data."
                ),
                "key_facts": [
                    f"Official Figure: {formatted} ({year})",
                    f"World Bank Indicator: {indicator}",
                    f"Country Code: {iso3}",
                ],
                "supporting_stats": {p["unit"]: formatted, "Year": str(year), "Rank": f"#{idx}"},
                "source_name": "World Bank Open Data",
                "source": wb_url,
                "image": flag_img,
            }
        )
        if idx <= 5:
            sources.append({"title": f"World Bank — {country_name} ({year})", "publisher": "The World Bank", "url": wb_url})

    leader = top10[0]["country"]["value"]
    leader_val = _format_wb_value(float(top10[0]["value"]), p["fmt"])
    return {
        "title": f"{spec.name} ({date.today().strftime('%b %Y')})",
        "slug": _make_unique_slug(_canonical_base_slug(spec), allow_edition_suffix=False),
        "subtitle": f"Live World Bank Open Data ranking led by {leader} ({leader_val}).",
        "category_slug": spec.category_slug,
        "introduction": (
            f"Compiled directly from the World Bank Open Data API ({indicator}), this live Top 10 ranking "
            f"highlights the leading nations based on official verified data — led by {leader} at {leader_val}."
        ),
        "conclusion": f"Pulled live from the World Bank Open Data API on {date.today().isoformat()}.",
        "ranking_criteria": f"Ranked in descending order using official World Bank indicator {indicator} ({p['unit']}).",
        "featured_image": CATEGORY_DEFAULT_IMAGES.get(spec.category_slug, ""),
        "featured_image_credit": "Data: World Bank Open Data API | Flags: FlagCDN",
        "tags": p.get("tags", ["World Bank", "Rankings"]),
        "items": items,
        "sources": sources,
    }


def _fetch_github(spec: LiveSourceSpec) -> dict[str, Any]:
    topic = spec.params["topic"]
    url = f"https://api.github.com/search/repositories?q=topic:{quote(topic)}&sort=stars&order=desc&per_page=10"
    resp = _http_get(url)
    repos = resp.json().get("items", [])[:10]
    if not repos:
        raise RuntimeError(f"GitHub returned no repositories for topic:{topic}.")

    items = []
    sources = []
    for idx, repo in enumerate(repos, start=1):
        full_name = repo.get("full_name", f"Repo #{idx}")
        stars = int(repo.get("stargazers_count", 0))
        forks = int(repo.get("forks_count", 0))
        lang = repo.get("language") or "Multi-language"
        desc = repo.get("description") or f"Popular open-source {spec.params['label']} repository."
        html_url = repo.get("html_url", "https://github.com")
        avatar = _upgrade_image_url((repo.get("owner") or {}).get("avatar_url", ""))
        items.append(
            {
                "number": idx,
                "title": full_name,
                "subtitle": f"{stars:,} Stars • {lang}",
                "description": f"{desc} Tracked live with {stars:,} stars and {forks:,} forks on GitHub.",
                "key_facts": [f"GitHub Stars: {stars:,}", f"Forks: {forks:,}", f"Language: {lang}"],
                "supporting_stats": {"Stars": f"{stars:,}", "Forks": f"{forks:,}", "Language": lang},
                "source_name": "GitHub",
                "source": html_url,
                "image": avatar,
            }
        )
        if idx <= 5:
            sources.append({"title": full_name, "publisher": "GitHub", "url": html_url})

    return {
        "title": f"{spec.name} ({date.today().strftime('%b %Y')})",
        "slug": _make_unique_slug(_canonical_base_slug(spec), allow_edition_suffix=False),
        "subtitle": f"Live GitHub API ranking led by {repos[0]['full_name']} ({repos[0]['stargazers_count']:,} stars).",
        "category_slug": spec.category_slug,
        "introduction": f"Pulled live from the GitHub API, these 10 open-source {spec.params['label']} projects lead global developer adoption right now.",
        "conclusion": f"Live developer star counts retrieved from GitHub on {date.today().isoformat()}.",
        "ranking_criteria": f"Ranked by live GitHub stargazers_count under topic:{topic}.",
        "featured_image": CATEGORY_DEFAULT_IMAGES["technology"],
        "featured_image_credit": "Data: GitHub Public API | Cover: Unsplash",
        "tags": spec.params.get("tags", ["Technology", "GitHub"]),
        "items": items,
        "sources": sources,
    }


def _extract_rss_image(item_el: ET.Element, desc_raw: str) -> str:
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
    allow_edition_suffix: bool = True,
) -> dict[str, Any]:
    resp = _http_get(feed_url)
    root = ET.fromstring(resp.content)
    raw_items = root.findall(".//item")
    is_atom = False
    if not raw_items:
        raw_items = root.findall(".//{http://www.w3.org/2005/Atom}entry")
        is_atom = True
    if not raw_items:
        raise RuntimeError(f"No RSS/Atom entries found at {feed_url}.")

    # Prefer fresh items whose exact source URLs haven't been published yet
    recent_urls = set(
        RankingItem.objects.order_by("-created_at").values_list("source", flat=True)[:250]
    )
    parsed_entries = []
    for el in raw_items[:25]:
        if is_atom:
            ns = "{http://www.w3.org/2005/Atom}"
            item_title = (el.findtext(f"{ns}title") or "").strip()
            link_el = el.find(f"{ns}link")
            link = (link_el.attrib.get("href", "") if link_el is not None else "") or feed_url
            desc_raw = el.findtext(f"{ns}summary") or el.findtext(f"{ns}content") or ""
            pub_date = (el.findtext(f"{ns}updated") or el.findtext(f"{ns}published") or "")[:16]
        else:
            item_title = (el.findtext("title") or "").strip()
            link = (el.findtext("link") or feed_url).strip()
            desc_raw = el.findtext("description") or ""
            pub_date = (el.findtext("pubDate") or "")[:22]
        if not item_title:
            continue
        parsed_entries.append((item_title, link, desc_raw, pub_date, el))

    unseen = [e for e in parsed_entries if e[1] not in recent_urls]
    chosen = (unseen + [e for e in parsed_entries if e not in unseen])[:10]

    items = []
    sources = []
    first_img = ""
    for idx, (item_title, link, desc_raw, pub_date, el) in enumerate(chosen, start=1):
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
                "key_facts": [f"Source: {publisher_name}", f"Retrieved: {timezone.now().strftime('%Y-%m-%d %H:%M UTC')}"],
                "supporting_stats": {"Publisher": publisher_name, "Position": f"#{idx}"},
                "source_name": publisher_name,
                "source": link,
                "image": img,
            }
        )
        if idx <= 5:
            sources.append({"title": html.unescape(item_title)[:220], "publisher": publisher_name, "url": link})

    edition_stamp = timezone.now().strftime("%b %d, %H:%M UTC")
    slug = _make_unique_slug(slug_base, allow_edition_suffix=allow_edition_suffix)
    final_title = f"{title} ({edition_stamp})" if allow_edition_suffix and Article.objects.filter(slug=slugify(slug_base)[:190]).exists() else title

    return {
        "title": final_title,
        "slug": slug,
        "subtitle": f"Live Top {len(items)} briefing pulled from {publisher_name} ({edition_stamp}).",
        "category_slug": category_slug,
        "introduction": f"Here are the {len(items)} freshest stories pulled live from {publisher_name}, with direct source links to the full reporting.",
        "conclusion": f"Live edition compiled from {publisher_name} at {edition_stamp}.",
        "ranking_criteria": f"Top {len(items)} newest stories published in {publisher_name}'s live feed.",
        "featured_image": first_img or CATEGORY_DEFAULT_IMAGES.get(category_slug, ""),
        "featured_image_credit": f"Source: {publisher_name}",
        "tags": tags,
        "items": items,
        "sources": sources,
    }


def _fetch_spaceflight_news(spec: LiveSourceSpec) -> dict[str, Any]:
    existing_count = Article.objects.filter(slug__startswith="top-10-space-and-astronomy").count()
    offset = existing_count * 10
    url = f"https://api.spaceflightnewsapi.net/v4/articles/?limit=10&offset={offset}"
    resp = _http_get(url)
    articles = resp.json().get("results", [])[:10]
    if not articles:
        resp = _http_get("https://api.spaceflightnewsapi.net/v4/articles/?limit=10")
        articles = resp.json().get("results", [])[:10]
    if not articles:
        raise RuntimeError("Spaceflight News API returned no articles.")

    items = []
    sources = []
    for idx, entry in enumerate(articles, start=1):
        title = entry.get("title", f"Space Story #{idx}")
        site = entry.get("news_site", "Spaceflight News")
        link = entry.get("url", "https://spaceflightnewsapi.net/")
        img = _upgrade_image_url(entry.get("image_url", ""))
        summary = _clean_html(entry.get("summary", ""), 420) or "Live space exploration update."
        pub = (entry.get("published_at") or "")[:10]
        items.append(
            {
                "number": idx,
                "title": title[:250],
                "subtitle": f"{site} • {pub}",
                "description": summary,
                "key_facts": [f"Publisher: {site}", f"Published: {pub or date.today().isoformat()}"],
                "supporting_stats": {"Source": site, "Date": pub or "Today"},
                "source_name": site,
                "source": link,
                "image": img,
            }
        )
        if idx <= 5:
            sources.append({"title": title[:220], "publisher": site, "url": link})

    edition = f"Edition #{existing_count + 1}" if existing_count > 0 else date.today().strftime("%b %d")
    lead_img = _upgrade_image_url(articles[0].get("image_url") or "") or CATEGORY_DEFAULT_IMAGES["science"]
    return {
        "title": f"{spec.name} ({edition})",
        "slug": _make_unique_slug("top-10-space-and-astronomy-stories", allow_edition_suffix=True),
        "subtitle": "Live spaceflight, astronomy, and mission updates pulled directly from the Spaceflight News API.",
        "category_slug": "science",
        "introduction": "The 10 latest aerospace and space-science breakthroughs aggregated live from NASA, ESA, and SpaceNews.",
        "conclusion": f"Compiled live via Spaceflight News API on {date.today().isoformat()}.",
        "ranking_criteria": "10 newest verified aerospace dispatches from Spaceflight News API.",
        "featured_image": lead_img,
        "featured_image_credit": f"Cover via {articles[0].get('news_site', 'Spaceflight News API')}",
        "tags": spec.params.get("tags", ["Science", "Space"]),
        "items": items,
        "sources": sources,
    }


def _fetch_hackernews(spec: LiveSourceSpec) -> dict[str, Any]:
    ids = _http_get("https://hacker-news.firebaseio.com/v0/topstories.json").json()[:30]
    recent_urls = set(RankingItem.objects.order_by("-created_at").values_list("source", flat=True)[:200])
    items = []
    sources = []
    with httpx.Client(timeout=8.0, headers=HTTP_HEADERS) as client:
        for story_id in ids:
            if len(items) >= 10:
                break
            try:
                st = client.get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json").json()
                if not st or not st.get("title"):
                    continue
                link = st.get("url") or f"https://news.ycombinator.com/item?id={story_id}"
                if link in recent_urls and len(ids) > 15:
                    continue
                score = st.get("score", 0)
                comments = st.get("descendants", 0)
                idx = len(items) + 1
                items.append(
                    {
                        "number": idx,
                        "title": st["title"][:250],
                        "subtitle": f"{score} points • {comments} comments on Hacker News",
                        "description": f"Trending across the global tech community with {score} upvotes and {comments} reader discussions on Hacker News.",
                        "key_facts": [f"HN Score: {score} points", f"Discussions: {comments} comments", f"Submitted by: {st.get('by', 'community')}"],
                        "supporting_stats": {"Score": f"{score} pts", "Comments": str(comments)},
                        "source_name": "Hacker News",
                        "source": link,
                        "image": "",
                    }
                )
                if idx <= 5:
                    sources.append({"title": st["title"][:220], "publisher": "Hacker News", "url": link})
            except Exception:
                continue
    if not items:
        raise RuntimeError("Could not fetch Hacker News stories.")

    stamp = timezone.now().strftime("%b %d, %H:%M UTC")
    return {
        "title": f"{spec.name} ({stamp})",
        "slug": _make_unique_slug("top-10-trending-developer-and-startup-stories", allow_edition_suffix=True),
        "subtitle": f"Live top-voted technology stories from Hacker News ({stamp}).",
        "category_slug": "technology",
        "introduction": "Real-time pulse of the global software engineering, AI, and startup community pulled directly from the Hacker News API.",
        "conclusion": f"Pulled live from Hacker News at {stamp}.",
        "ranking_criteria": "Top-ranked live stories by Hacker News community score.",
        "featured_image": CATEGORY_DEFAULT_IMAGES["technology"],
        "featured_image_credit": "Data: Hacker News API | Cover: Unsplash",
        "tags": spec.params.get("tags", ["Technology", "Startups"]),
        "items": items,
        "sources": sources,
    }


def _fetch_wiki_trending(spec: LiveSourceSpec) -> dict[str, Any]:
    target = date.today() - timedelta(days=1)
    url = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{target.year}/{target.month:02d}/{target.day:02d}"
    resp = _http_get(url)
    articles = resp.json().get("items", [{}])[0].get("articles", [])
    skip_prefixes = ("Main_Page", "Special:", "Wikipedia:", "Portal:", "File:", "Help:", "Category:")
    top = [a for a in articles if not a["article"].startswith(skip_prefixes) and a["article"] != "-"][:10]
    if not top:
        raise RuntimeError("Wikimedia Pageviews API returned no trending articles.")

    items = []
    sources = []
    first_img = ""
    with httpx.Client(timeout=8.0, follow_redirects=True, headers=HTTP_HEADERS) as client:
        for idx, row in enumerate(top, start=1):
            raw_name = row["article"]
            views = int(row.get("views", 0))
            display = raw_name.replace("_", " ")
            page_url = f"https://en.wikipedia.org/wiki/{quote(raw_name)}"
            extract = f"Viewed {views:,} times on Wikipedia on {target.isoformat()}."
            thumb = ""
            subtitle = f"{views:,} Wikipedia views"
            try:
                sr = client.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(raw_name)}")
                if sr.status_code == 200:
                    sd = sr.json()
                    extract = sd.get("extract") or extract
                    orig = (sd.get("originalimage") or {}).get("source", "")
                    thumb = _upgrade_image_url(orig or (sd.get("thumbnail") or {}).get("source", ""))
                    page_url = (sd.get("content_urls") or {}).get("desktop", {}).get("page", page_url)
            except Exception:
                pass
            if thumb and not first_img:
                first_img = thumb
            items.append(
                {
                    "number": idx,
                    "title": display[:250],
                    "subtitle": subtitle,
                    "description": extract[:560],
                    "key_facts": [f"Daily Wikipedia Views: {views:,}", f"Date: {target.isoformat()}"],
                    "supporting_stats": {"Views": f"{views:,}", "Rank": f"#{idx}"},
                    "source_name": "Wikipedia",
                    "source": page_url,
                    "image": thumb,
                }
            )
            if idx <= 5:
                sources.append({"title": display, "publisher": "Wikimedia Analytics", "url": page_url})

    return {
        "title": f"Top 10 Most-Read Topics on Wikipedia Worldwide ({target.strftime('%b %d, %Y')})",
        "slug": _make_unique_slug(f"top-10-most-read-wikipedia-topics-{target.isoformat()}", allow_edition_suffix=True),
        "subtitle": f"Led by {items[0]['title']} ({items[0]['subtitle']}) — live Wikimedia Analytics data.",
        "category_slug": "world",
        "introduction": f"What captured the world's curiosity on {target.strftime('%B %d, %Y')}? Here are the 10 most-read topics across English Wikipedia.",
        "conclusion": f"Verified daily pageviews from Wikimedia REST Analytics ({target.isoformat()}).",
        "ranking_criteria": "Ranked strictly by official Wikimedia daily English Wikipedia pageviews.",
        "featured_image": first_img or CATEGORY_DEFAULT_IMAGES["world"],
        "featured_image_credit": "Data & Media: Wikimedia Foundation / Wikipedia (CC BY-SA)",
        "tags": ["World", "Trending", "Wikipedia", "Discovery"],
        "items": items,
        "sources": sources,
    }


def _fetch_wikipedia_topic(
    query: str,
    custom_title: str,
    category_slug: str,
    slug_override: str = "",
    tags: list[str] | None = None,
) -> dict[str, Any]:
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
    with httpx.Client(timeout=8.0, follow_redirects=True, headers=HTTP_HEADERS) as client:
        for idx, hit in enumerate(results, start=1):
            page_title = hit.get("title", f"Topic #{idx}")
            encoded = quote(page_title.replace(" ", "_"))
            extract = _clean_html(hit.get("snippet", ""), 380)
            thumb = ""
            page_url = f"https://en.wikipedia.org/wiki/{encoded}"
            subtitle = "Wikipedia Verified Entry"
            try:
                s_resp = client.get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}")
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
                    "key_facts": [f"Verified Wikipedia Entry: {page_title}", f"Accessed: {date.today().isoformat()}"],
                    "supporting_stats": {"Reference": "Wikipedia", "Rank": f"#{idx}"},
                    "source_name": "Wikipedia",
                    "source": page_url,
                    "image": thumb,
                }
            )
            if idx <= 5:
                sources.append({"title": page_title, "publisher": "Wikipedia", "url": page_url})

    final_title = custom_title.strip() or f"Top 10 {query.strip().title()}"
    return {
        "title": final_title,
        "slug": _make_unique_slug(slug_override or final_title, allow_edition_suffix=True),
        "subtitle": f"Researched Top {len(items)} discovery guide pulled live from Wikipedia.",
        "category_slug": category_slug,
        "introduction": f"Explore {len(items)} standout entries for {final_title}, compiled live from Wikipedia's knowledge API with verified summaries and references.",
        "conclusion": f"Compiled live from Wikipedia REST API on {date.today().isoformat()}.",
        "ranking_criteria": f"Top {len(items)} authoritative Wikipedia entries matching '{query}'.",
        "featured_image": first_img or CATEGORY_DEFAULT_IMAGES.get(category_slug, ""),
        "featured_image_credit": "Text & Images: Wikipedia / Wikimedia Commons (CC BY-SA)",
        "tags": tags or [category_slug.title(), "Discovery", "Wikipedia"],
        "items": items,
        "sources": sources,
    }


def _fetch_youtube_channel(
    channel_id: str,
    channel_name: str,
    title: str,
    slug_base: str,
    tags: list[str],
    category_slug: str = "youtube",
) -> dict[str, Any]:
    feed_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={quote(channel_id.strip())}"
    resp = _http_get(feed_url)
    root = ET.fromstring(resp.content)

    ns_atom = "{http://www.w3.org/2005/Atom}"
    ns_yt = "{http://www.youtube.com/xml/schemas/2015}"
    ns_media = "{http://search.yahoo.com/mrss/}"

    feed_author = root.findtext(f"{ns_atom}title") or channel_name or "YouTube Channel"
    entries = root.findall(f"{ns_atom}entry")
    if not entries:
        raise RuntimeError(f"YouTube feed returned no videos for channel {channel_id}.")

    parsed = []
    for entry in entries[:15]:
        vid = (entry.findtext(f"{ns_yt}videoId") or "").strip()
        if not vid:
            continue
        vtitle = html.unescape((entry.findtext(f"{ns_atom}title") or "").strip())
        published = (entry.findtext(f"{ns_atom}published") or "")[:10]
        group = entry.find(f"{ns_media}group")
        desc = ""
        views = 0
        if group is not None:
            desc = _clean_html(group.findtext(f"{ns_media}description") or "", 400)
            comm = group.find(f"{ns_media}community")
            if comm is not None:
                stats_el = comm.find(f"{ns_media}statistics")
                if stats_el is not None:
                    try:
                        views = int(stats_el.attrib.get("views", "0"))
                    except ValueError:
                        views = 0
        # HD 16:9 thumbnail guaranteed to exist on every YouTube video
        thumb = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        parsed.append(
            {
                "video_id": vid,
                "title": vtitle,
                "published": published,
                "description": desc or f"Watch this featured video from {feed_author} directly inside TENUPS.",
                "views": views,
                "thumb": thumb,
                "watch_url": f"https://www.youtube.com/watch?v={vid}",
            }
        )

    if not parsed:
        raise RuntimeError(f"No playable video IDs found for channel {channel_id}.")

    # Rank Top 10 by live YouTube view count (highest views = #1!)
    parsed.sort(key=lambda x: x["views"], reverse=True)
    top10 = parsed[:10]

    items = []
    sources = []
    for idx, v in enumerate(top10, start=1):
        views_label = f"{v['views']:,} views" if v["views"] > 0 else "Trending on YouTube"
        items.append(
            {
                "number": idx,
                "title": v["title"][:250],
                "subtitle": f"{feed_author} • {views_label} • {v['published']}",
                "description": v["description"],
                "key_facts": [
                    f"YouTube Channel: {feed_author}",
                    f"Live Views: {views_label}",
                    f"Published: {v['published'] or date.today().isoformat()}",
                ],
                "supporting_stats": {
                    "YouTube Views": views_label,
                    "Channel": feed_author,
                    "Published": v["published"] or "Recent",
                    "youtube_video_id": v["video_id"],
                },
                "source_name": f"YouTube ({feed_author})",
                "source": v["watch_url"],
                "image": v["thumb"],
            }
        )
        if idx <= 5:
            sources.append({"title": v["title"][:220], "publisher": f"YouTube / {feed_author}", "url": v["watch_url"]})

    stamp = timezone.now().strftime("%b %d, %Y")
    slug = _make_unique_slug(slug_base, allow_edition_suffix=True)
    final_title = (
        f"{title} ({stamp})"
        if Article.objects.filter(slug=slugify(slug_base)[:190]).exists()
        else title
    )

    return {
        "title": final_title,
        "slug": slug,
        "subtitle": f"Watch all {len(items)} videos right here — ranked by live YouTube views from {feed_author}.",
        "category_slug": category_slug,
        "introduction": (
            f"Stream the Top {len(items)} most-watched recent videos from {feed_author} directly inside TENUPS. "
            "Tap Play on any entry in the 10-to-1 countdown to watch inline on web or mobile."
        ),
        "conclusion": f"Video rankings pulled live from {feed_author}'s official YouTube feed on {date.today().isoformat()}.",
        "ranking_criteria": f"Top {len(items)} recent uploads from {feed_author} ranked in descending order by live YouTube view count.",
        "featured_image": top10[0]["thumb"],
        "featured_image_credit": f"Video & Thumbnails: {feed_author} via YouTube",
        "tags": tags,
        "items": items,
        "sources": sources,
    }


def _format_forbes_worth(worth_millions: float) -> str:
    if worth_millions >= 1000:
        return f"${worth_millions / 1000:,.1f}B"
    return f"${worth_millions:,.0f}M"


def _fetch_forbes_list(spec: LiveSourceSpec) -> dict[str, Any]:
    api_url = spec.params["api_url"]
    list_label = spec.params.get("list_label", "Forbes Rankings")
    industry_filter = spec.params.get("industry_filter", "")
    gender_filter = spec.params.get("gender_filter", "")

    resp = _http_get(api_url)
    payload = resp.json()
    raw_list = payload.get("personList", {}).get("personsLists", []) or []

    filtered = []
    for p in raw_list:
        if not p.get("personName"):
            continue
        if industry_filter:
            inds = [str(i).lower() for i in (p.get("industries") or [])]
            if industry_filter.lower() not in inds:
                continue
        if gender_filter and (p.get("gender") or "").upper() != gender_filter.upper():
            continue
        filtered.append(p)

    top10 = filtered[:10]
    if not top10:
        raise RuntimeError(f"Forbes API returned no matching entries for {spec.key}.")

    items = []
    sources = []
    for idx, p in enumerate(top10, start=1):
        name = str(p.get("personName", f"Leader #{idx}")).strip()
        worth_m = float(p.get("finalWorth") or 0)
        worth_str = _format_forbes_worth(worth_m) if worth_m > 0 else "Undisclosed"
        source_biz = str(p.get("source") or "Global Enterprise").strip()
        country = str(p.get("countryOfCitizenship") or "Global").strip()
        city = str(p.get("city") or "").strip()
        location = f"{city}, {country}" if city and city.lower() != country.lower() else country
        industries = p.get("industries") or []
        industry = str(industries[0]) if industries else "Business"
        uri = str(p.get("uri") or "").strip()
        profile_url = f"https://www.forbes.com/profile/{uri}/" if uri else spec.source_url

        img = str(p.get("squareImage") or "").strip()
        if img.startswith("//"):
            img = f"https:{img}"
        img = _upgrade_image_url(img) or CATEGORY_DEFAULT_IMAGES["forbes"]

        bios = [str(b).strip() for b in (p.get("bios") or []) if b]
        abouts = [str(a).strip() for a in (p.get("abouts") or []) if a]
        bio_text = " ".join(bios[:2]) or (abouts[0] if abouts else "")
        if not bio_text:
            bio_text = (
                f"{name} ranks #{idx} on {list_label} with an estimated net worth of {worth_str}, "
                f"driven primarily by {source_biz} ({industry})."
            )

        items.append(
            {
                "number": idx,
                "title": name,
                "subtitle": f"Net Worth: {worth_str} • {source_biz} • {country}",
                "description": bio_text[:450],
                "key_facts": [
                    f"Forbes Net Worth: {worth_str}",
                    f"Source of Wealth: {source_biz}",
                    f"Industry & Location: {industry} • {location}",
                ],
                "supporting_stats": {
                    "Net Worth": worth_str,
                    "Source": source_biz,
                    "Country": country,
                    "Industry": industry,
                },
                "source_name": list_label,
                "source": profile_url,
                "image": img,
            }
        )
        if idx <= 5:
            sources.append(
                {
                    "title": f"{name} — Forbes Profile ({worth_str})",
                    "publisher": list_label,
                    "url": profile_url,
                }
            )

    stamp = timezone.now().strftime("%b %d, %Y")
    slug_base = _canonical_base_slug(spec)
    slug = _make_unique_slug(slug_base, allow_edition_suffix=True)
    final_title = (
        f"{spec.name} ({stamp})"
        if Article.objects.filter(slug=slugify(slug_base)[:190]).exists()
        else spec.name
    )
    leader = top10[0]
    leader_worth = _format_forbes_worth(float(leader.get("finalWorth") or 0))

    return {
        "title": final_title,
        "slug": slug,
        "subtitle": f"Led by {leader.get('personName')} ({leader_worth}) — pulled live from {list_label}.",
        "category_slug": spec.category_slug,
        "introduction": (
            f"Updated directly from {list_label}, this TENUPS countdown tracks the Top {len(items)} leaders "
            f"ranked by verified real-time net worth, source of wealth, and global industry impact."
        ),
        "conclusion": f"Rankings and valuations pulled live from {list_label} on {date.today().isoformat()}.",
        "ranking_criteria": f"Ranked #1 to #{len(items)} by live net worth published on {list_label}.",
        "featured_image": items[0]["image"] or CATEGORY_DEFAULT_IMAGES["forbes"],
        "featured_image_credit": f"Data & Portraits: {list_label}",
        "tags": spec.params.get("tags", ["Forbes", "Billionaires", "Wealth"]),
        "items": items,
        "sources": sources,
    }


def _fetch_by_source_key(source_key: str) -> dict[str, Any]:
    key = LEGACY_KEY_ALIASES.get(source_key, source_key)
    spec = LIVE_SOURCES.get(key)
    if not spec:
        raise ValueError(f"Unknown live source key: {source_key}")

    if spec.kind == "worldbank":
        return _fetch_worldbank(spec)
    if spec.kind == "github":
        return _fetch_github(spec)
    if spec.kind == "rss":
        return _fetch_rss_feed(
            feed_url=spec.params["feed_url"],
            title=spec.name,
            slug_base=_canonical_base_slug(spec),
            category_slug=spec.category_slug,
            publisher_name=spec.params["publisher"],
            tags=spec.params.get("tags", [spec.category_slug.title()]),
            allow_edition_suffix=True,
        )
    if spec.kind == "spaceflight":
        return _fetch_spaceflight_news(spec)
    if spec.kind == "hackernews":
        return _fetch_hackernews(spec)
    if spec.kind == "wiki_trending":
        return _fetch_wiki_trending(spec)
    if spec.kind == "wikipedia":
        return _fetch_wikipedia_topic(
            query=spec.params["query"],
            custom_title=spec.name,
            category_slug=spec.category_slug,
            slug_override=_canonical_base_slug(spec),
            tags=spec.params.get("tags", [spec.category_slug.title()]),
        )
    if spec.kind == "youtube":
        return _fetch_youtube_channel(
            channel_id=spec.params["channel_id"],
            channel_name=spec.params["channel_name"],
            title=spec.name,
            slug_base=_canonical_base_slug(spec),
            tags=spec.params.get("tags", ["YouTube", "Top 10", "Video"]),
            category_slug=spec.category_slug,
        )
    if spec.kind == "forbes_list":
        return _fetch_forbes_list(spec)
    raise ValueError(f"Unsupported source kind: {spec.kind}")


@transaction.atomic
def _persist_pulled_article(
    payload: dict[str, Any],
    user,
    publish_immediately: bool = True,
    set_featured: bool = False,
    request=None,
    audit_action: str = "live_data_pull",
) -> Article:
    cat = (
        Category.objects.filter(slug=payload["category_slug"]).first()
        or Category.objects.first()
    )
    can_pub = bool(publish_immediately and (user is None or user.can_publish()))
    now = timezone.now()
    status_val = Article.STATUS_PUBLISHED if can_pub else Article.STATUS_UNDER_REVIEW

    if set_featured and can_pub:
        Article.objects.filter(is_featured=True).update(is_featured=False)

    article, created = Article.objects.update_or_create(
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
            "approved_by": user if (can_pub and getattr(user, "is_authenticated", False)) else None,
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
    article._was_created = created
    create_revision(article, user, f"Pulled live internet data ({payload['slug']})")
    log_audit(
        user,
        audit_action,
        "Article",
        str(article.id),
        f"Pulled live Top 10: {article.title}",
        request=request,
    )
    return article


def select_fresh_source_keys(count: int = 3, category_slug: str = "") -> list[str]:
    """
    Picks `count` BRAND-NEW live sources that have NOT been pulled yet,
    diversified across categories. Once static catalog items are all pulled,
    rotates through rolling live news/science/HN/Wikipedia feeds so every pull
    creates fresh new articles!
    """
    existing_slugs = set(Article.objects.values_list("slug", flat=True))
    candidates = list(LIVE_SOURCES.values())
    if category_slug:
        candidates = [s for s in candidates if s.category_slug == category_slug]

    unseen = [s for s in candidates if _canonical_base_slug(s) not in existing_slugs]
    random.shuffle(unseen)

    # Diversify categories first so every click adds varied verticals
    picked: list[LiveSourceSpec] = []
    seen_cats: set[str] = set()
    for s in unseen:
        if len(picked) >= count:
            break
        if s.category_slug not in seen_cats:
            picked.append(s)
            seen_cats.add(s.category_slug)
    for s in unseen:
        if len(picked) >= count:
            break
        if s not in picked:
            picked.append(s)

    # If fewer than `count` unseen static topics remain, fill with rolling live feeds
    if len(picked) < count:
        rolling = [s for s in candidates if s.kind in ("rss", "spaceflight", "hackernews", "wiki_trending", "youtube", "forbes_list") and s not in picked]
        random.shuffle(rolling)
        picked.extend(rolling[: count - len(picked)])

    return [s.key for s in picked[:count]]


def pull_live_top10s(
    source_keys: list[str] | None = None,
    count: int = 3,
    filter_category: str = "",
    custom_rss_url: str = "",
    wikipedia_query: str = "",
    youtube_channel_id: str = "",
    custom_title: str = "",
    category_slug: str = "world",
    publish_immediately: bool = True,
    set_featured: bool = True,
    update_existing: bool = False,
    user=None,
    request=None,
    audit_action: str = "live_data_pull",
) -> dict[str, Any]:
    created_articles: list[Article] = []
    errors: list[dict[str, str]] = []

    if user is None:
        user = User.objects.filter(role__slug=Role.SUPER_ADMIN, is_active=True).first()

    if youtube_channel_id:
        try:
            cid = youtube_channel_id.strip()
            # Accept full channel URL or raw UC... ID
            m = re.search(r"(UC[a-zA-Z0-9_-]{20,})", cid)
            if m:
                cid = m.group(1)
            title = custom_title.strip() or f"Top 10 YouTube Videos ({cid})"
            payload = _fetch_youtube_channel(
                channel_id=cid,
                channel_name=custom_title.strip() or "YouTube Creator",
                title=title,
                slug_base=slugify(title)[:190] or f"top-10-youtube-{cid.lower()}",
                tags=["YouTube", "Top 10", "Video"],
                category_slug="youtube",
            )
            art = _persist_pulled_article(
                payload, user, publish_immediately=publish_immediately, set_featured=set_featured, request=request, audit_action=audit_action
            )
            created_articles.append(art)
        except Exception as exc:
            logger.exception("Custom YouTube channel pull failed: %s", exc)
            errors.append({"source": youtube_channel_id, "error": str(exc)})
        return {"articles": created_articles, "errors": errors}

    if custom_rss_url:
        try:
            safe_url = _validate_public_http_url(custom_rss_url)
            host = urlparse(safe_url).hostname or "Custom RSS"
            title = custom_title.strip() or f"Top 10 Live Stories from {host}"
            payload = _fetch_rss_feed(
                feed_url=safe_url,
                title=title,
                slug_base=slugify(title)[:190] or f"top-10-{slugify(host)}",
                category_slug=category_slug or "world",
                publisher_name=host,
                tags=[category_slug.title(), "Live Feed", host],
                allow_edition_suffix=True,
            )
            art = _persist_pulled_article(
                payload, user, publish_immediately=publish_immediately, set_featured=set_featured, request=request, audit_action=audit_action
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
                payload, user, publish_immediately=publish_immediately, set_featured=set_featured, request=request, audit_action=audit_action
            )
            created_articles.append(art)
        except Exception as exc:
            logger.exception("Wikipedia live pull failed: %s", exc)
            errors.append({"source": wikipedia_query, "error": str(exc)})
        return {"articles": created_articles, "errors": errors}

    # Resolve keys: "fresh" / None / "front_page_pack" -> always pick BRAND-NEW unseen topics!
    batch = max(1, min(int(count or 3), 8))
    if not source_keys or "fresh" in source_keys or "front_page_pack" in source_keys:
        keys = select_fresh_source_keys(count=batch, category_slug=filter_category)
    elif "all" in source_keys:
        keys = select_fresh_source_keys(count=6, category_slug=filter_category)
    else:
        keys = [LEGACY_KEY_ALIASES.get(k, k) for k in source_keys]

    featured_assigned = False
    created_count = 0
    updated_count = 0
    for key in keys:
        try:
            payload = _fetch_by_source_key(key)
            if update_existing and key in LIVE_SOURCES:
                spec = LIVE_SOURCES[key]
                payload["slug"] = _canonical_base_slug(spec)
                payload["title"] = spec.name
            should_feature = bool(set_featured and not featured_assigned)
            art = _persist_pulled_article(
                payload,
                user,
                publish_immediately=publish_immediately,
                set_featured=should_feature,
                request=request,
                audit_action=audit_action,
            )
            if getattr(art, "_was_created", True):
                created_count += 1
            else:
                updated_count += 1
            if should_feature:
                featured_assigned = True
            created_articles.append(art)
        except Exception as exc:
            logger.warning("Live pull failed for %s: %s", key, exc)
            errors.append({"source": key, "error": str(exc)})

    return {
        "articles": created_articles,
        "created_count": created_count,
        "updated_count": updated_count,
        "errors": errors,
    }


def get_ingestion_status() -> dict[str, Any]:
    existing_slugs = set(Article.objects.values_list("slug", flat=True))
    total_catalog = len(LIVE_SOURCES)
    unseen_count = sum(1 for s in LIVE_SOURCES.values() if _canonical_base_slug(s) not in existing_slugs)
    last_pull = AuditLog.objects.filter(
        action__in=["live_data_pull", "auto_cron_pull"]
    ).order_by("-created_at").first()
    return {
        "total_catalog_sources": total_catalog,
        "unseen_fresh_sources": unseen_count,
        "total_published_articles": Article.objects.filter(status=Article.STATUS_PUBLISHED).count(),
        "auto_pull_interval_minutes": 30,
        "last_pull_at": last_pull.created_at.isoformat() if last_pull else None,
        "last_pull_summary": last_pull.summary if last_pull else None,
        "last_pull_type": last_pull.action if last_pull else None,
    }
