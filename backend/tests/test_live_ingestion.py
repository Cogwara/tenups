from unittest.mock import MagicMock, patch
import pytest

from apps.content.ingestion import select_fresh_source_keys, _upgrade_image_url
from apps.content.models import Article
from tests.conftest import auth_client


MOCK_WORLDBANK_JSON = [
    {"page": 1, "pages": 1, "total": 10},
    [
        {"country": {"id": "ZA", "value": "South Africa"}, "countryiso3code": "ZAF", "date": "2024", "value": 400000000000},
        {"country": {"id": "EG", "value": "Egypt, Arab Rep."}, "countryiso3code": "EGY", "date": "2024", "value": 380000000000},
        {"country": {"id": "NG", "value": "Nigeria"}, "countryiso3code": "NGA", "date": "2024", "value": 360000000000},
        {"country": {"id": "DZ", "value": "Algeria"}, "countryiso3code": "DZA", "date": "2024", "value": 260000000000},
        {"country": {"id": "ET", "value": "Ethiopia"}, "countryiso3code": "ETH", "date": "2024", "value": 160000000000},
        {"country": {"id": "MA", "value": "Morocco"}, "countryiso3code": "MAR", "date": "2024", "value": 150000000000},
        {"country": {"id": "KE", "value": "Kenya"}, "countryiso3code": "KEN", "date": "2024", "value": 115000000000},
        {"country": {"id": "AO", "value": "Angola"}, "countryiso3code": "AGO", "date": "2024", "value": 90000000000},
        {"country": {"id": "GH", "value": "Ghana"}, "countryiso3code": "GHA", "date": "2024", "value": 76000000000},
        {"country": {"id": "TZ", "value": "Tanzania"}, "countryiso3code": "TZA", "date": "2024", "value": 75000000000},
    ],
]

MOCK_RSS_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
  <channel>
    <title>Test News</title>
    <item>
      <title>Nigeria Fintech Hits New Milestone</title>
      <link>https://example.com/news/1</link>
      <description>&lt;p&gt;Record instant transfer volume recorded across Nigeria.&lt;/p&gt;</description>
      <pubDate>Sun, 29 Nov 2026 10:00:00 GMT</pubDate>
      <media:thumbnail url="https://example.com/img1.jpg" />
    </item>
    <item>
      <title>Lagos Startup Raises Expansion Round</title>
      <link>https://example.com/news/2</link>
      <description>Expansion across West Africa.</description>
      <pubDate>Sun, 29 Nov 2026 09:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""


@pytest.mark.django_db
def test_live_sources_listing_and_rbac(seeded_db):
    reader_client = auth_client(seeded_db["reader"])
    admin_client = auth_client(seeded_db["admin"])

    assert reader_client.get("/api/v1/admin/ingest/sources/").status_code == 403
    res = admin_client.get("/api/v1/admin/ingest/sources/")
    assert res.status_code == 200
    assert len(res.data["sources"]) >= 50
    assert res.data["status"]["auto_pull_interval_minutes"] == 30


@pytest.mark.django_db
def test_admin_pull_rotates_new_articles_every_click(seeded_db):
    admin_client = auth_client(seeded_db["admin"])
    mock_resp = MagicMock()
    mock_resp.json.return_value = MOCK_WORLDBANK_JSON

    with patch("apps.content.ingestion._http_get", return_value=mock_resp):
        res1 = admin_client.post(
            "/api/v1/admin/ingest/pull/",
            {"source_keys": ["wb_africa_gdp"], "publish_immediately": True, "set_featured": True},
            format="json",
        )
    assert res1.status_code == 201
    slug1 = res1.data["articles"][0]["slug"]

    # Next fresh selection MUST skip wb_africa_gdp because it was already pulled!
    next_keys = select_fresh_source_keys(count=5, category_slug="africa")
    assert "wb_africa_gdp" not in next_keys

    art = Article.objects.get(slug=slug1)
    assert art.status == Article.STATUS_PUBLISHED
    assert art.is_featured is True
    assert art.ranking_items.count() == 10
    assert art.ranking_items.get(number=1).title == "South Africa"


@pytest.mark.django_db
def test_cron_endpoint_auth_and_fresh_pull(api_client, seeded_db, monkeypatch):
    monkeypatch.setenv("CRON_SECRET", "super-secret-cron-token")

    # Reject missing/wrong token
    assert api_client.post("/api/v1/cron/pull-live/").status_code == 401
    assert (
        api_client.post(
            "/api/v1/cron/pull-live/",
            HTTP_AUTHORIZATION="Bearer wrong-token",
        ).status_code
        == 401
    )

    # Valid token pulls fresh article
    mock_resp = MagicMock()
    mock_resp.json.return_value = MOCK_WORLDBANK_JSON
    with patch("apps.content.ingestion.select_fresh_source_keys", return_value=["wb_world_gdp"]), \
         patch("apps.content.ingestion._http_get", return_value=mock_resp):
        res = api_client.post(
            "/api/v1/cron/pull-live/?count=1",
            HTTP_AUTHORIZATION="Bearer super-secret-cron-token",
        )
    assert res.status_code == 201
    assert res.data["pulled_count"] == 1


@pytest.mark.django_db
def test_custom_rss_pull_and_ssrf_block(seeded_db):
    admin_client = auth_client(seeded_db["admin"])

    bad = admin_client.post(
        "/api/v1/admin/ingest/pull/",
        {"custom_rss_url": "http://127.0.0.1:8000/secret", "category_slug": "nigeria"},
        format="json",
    )
    assert bad.status_code == 502

    mock_resp = MagicMock()
    mock_resp.content = MOCK_RSS_XML
    with patch("apps.content.ingestion._validate_public_http_url", return_value="https://example.com/feed"), \
         patch("apps.content.ingestion._http_get", return_value=mock_resp):
        res = admin_client.post(
            "/api/v1/admin/ingest/pull/",
            {
                "custom_rss_url": "https://example.com/feed",
                "custom_title": "Top Nigerian Fintech Headlines",
                "category_slug": "nigeria",
                "publish_immediately": True,
            },
            format="json",
        )
    assert res.status_code == 201
    assert res.data["pulled_count"] == 1


def test_hd_image_url_upgrades():
    assert "/1024/" in _upgrade_image_url(
        "https://ichef.bbci.co.uk/ace/standard/240/cpsprodpb/abc/live/photo.jpg"
    )
    wp = _upgrade_image_url(
        "https://i0.wp.com/media.premiumtimesng.com/wp-content/files/2026/11/img.png?fit=738%2C319&amp;ssl=1"
    )
    assert "fit=" not in wp
    assert "&amp;" not in wp
    assert "1024px-" in _upgrade_image_url(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Photo.jpg/320px-Photo.jpg"
    )
    assert "s=640" in _upgrade_image_url("https://avatars.githubusercontent.com/u/12345?v=4")


MOCK_YOUTUBE_ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
  <title>WatchMojo</title>
  <entry>
    <yt:videoId>nhIkNBcYULM</yt:videoId>
    <title>Top 10 Movie Moments of All Time</title>
    <published>2026-11-28T14:00:00+00:00</published>
    <media:group>
      <media:description>Iconic cinema moments counted down 10 to 1.</media:description>
      <media:community>
        <media:statistics views="1250000"/>
      </media:community>
    </media:group>
  </entry>
  <entry>
    <yt:videoId>ZvqYNSnsIDY</yt:videoId>
    <title>Top 10 Tech Breakthroughs</title>
    <published>2026-11-27T14:00:00+00:00</published>
    <media:group>
      <media:description>Latest technology highlights.</media:description>
      <media:community>
        <media:statistics views="450000"/>
      </media:community>
    </media:group>
  </entry>
</feed>
"""


@pytest.mark.django_db
def test_youtube_channel_pull_creates_playable_top10(seeded_db):
    admin_client = auth_client(seeded_db["admin"])
    mock_resp = MagicMock()
    mock_resp.content = MOCK_YOUTUBE_ATOM
    with patch("apps.content.ingestion._http_get", return_value=mock_resp):
        res = admin_client.post(
            "/api/v1/admin/ingest/pull/",
            {"source_keys": ["yt_watchmojo"], "publish_immediately": True},
            format="json",
        )
    assert res.status_code == 201
    art = Article.objects.get(slug=res.data["articles"][0]["slug"])
    assert art.category.slug == "youtube"
    top_item = art.ranking_items.get(number=1)
    assert top_item.supporting_stats["youtube_video_id"] == "nhIkNBcYULM"
    assert top_item.source == "https://www.youtube.com/watch?v=nhIkNBcYULM"

