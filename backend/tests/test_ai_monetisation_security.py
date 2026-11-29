from unittest.mock import patch
import pytest

from apps.ai_engine.models import AIProvider, AIUsageLog
from apps.ai_engine.providers import AIProviderError, AIResponse
from apps.content.models import Article
from tests.conftest import auth_client


@pytest.mark.django_db
def test_ai_studio_never_auto_publishes_and_never_exposes_keys(seeded_db):
    editor_client = auth_client(seeded_db["editor"])

    # Providers list never leaks secrets
    p_res = editor_client.get("/api/v1/admin/ai/providers/")
    assert p_res.status_code == 200
    assert len(p_res.data) == 3
    for prov in p_res.data:
        assert "api_key" not in prov
        assert "api_key_configured" in prov

    # Topic discovery (up to 30)
    t_res = editor_client.post(
        "/api/v1/admin/ai/topics/",
        {"category_slug": "nigeria", "region_focus": "nigeria", "count": 15, "save_ideas": True},
        format="json",
    )
    assert t_res.status_code == 200
    assert t_res.data["count"] == 15
    assert len(t_res.data["saved_ids"]) == 15

    # Research brief
    r_res = editor_client.post(
        "/api/v1/admin/ai/research/",
        {"topic": "Top 10 Solar Companies in Nigeria", "category_slug": "nigeria"},
        format="json",
    )
    assert r_res.status_code == 201
    assert r_res.data["research_report"]["human_approved"] is False

    # Generate article -> MUST be AI Generated draft, NEVER Published!
    a_res = editor_client.post(
        "/api/v1/admin/ai/generate-article/",
        {
            "topic": "Top 10 Solar Companies in Nigeria",
            "category_slug": "nigeria",
            "article_type": "top_10",
            "research_report_id": r_res.data["research_report"]["id"],
        },
        format="json",
    )
    assert a_res.status_code == 201
    assert a_res.data["article"]["status"] == Article.STATUS_AI_GENERATED
    assert a_res.data["article"]["ai_generated"] is True
    assert len(a_res.data["article"]["ranking_items"]) == 10

    # Social media pack
    s_res = editor_client.post(
        "/api/v1/admin/ai/social-content/",
        {"article_id": a_res.data["article"]["id"], "video_duration": "30 seconds"},
        format="json",
    )
    assert s_res.status_code == 200
    pack = s_res.data["social_content"]
    for key in ("facebook_post", "instagram_caption", "x_post", "linkedin_post", "tiktok_script", "youtube_shorts_script"):
        assert key in pack

    # Usage endpoint logs calls
    u_res = editor_client.get("/api/v1/admin/ai/usage/")
    assert u_res.status_code == 200
    assert u_res.data["totals"]["total_requests"] >= 4


@pytest.mark.django_db
def test_ai_provider_automatic_fallback_on_rate_limit(seeded_db):
    editor_client = auth_client(seeded_db["editor"])

    with patch("apps.ai_engine.providers.GeminiProvider.is_configured", return_value=True), \
         patch("apps.ai_engine.providers.GeminiProvider.generate_json", side_effect=AIProviderError("Rate limit", 429, rate_limited=True)), \
         patch("apps.ai_engine.providers.GroqProvider.is_configured", return_value=True), \
         patch(
             "apps.ai_engine.providers.GroqProvider.generate_json",
             return_value=AIResponse(
                 content='{"topics": [{"topic": "Top 10 Fallback Topic", "category_slug": "world", "description": "desc", "trend_score": 90, "priority": "high", "region_focus": "global", "seo_headlines": ["H1"]}]}',
                 provider_slug="groq",
                 model_name="llama-3.3-70b-versatile",
                 prompt_tokens=100,
                 completion_tokens=200,
                 total_tokens=300,
                 latency_ms=400,
             ),
         ):
        res = editor_client.post(
            "/api/v1/admin/ai/topics/",
            {"count": 1, "provider": "gemini"},
            format="json",
        )
        assert res.status_code == 200
        assert res.data["provider_used"] == "groq"
        assert AIUsageLog.objects.filter(provider_slug="gemini", status="rate_limited").exists()
        assert AIUsageLog.objects.filter(provider_slug="groq", status="fallback").exists()


@pytest.mark.django_db
def test_monetisation_ads_and_affiliate_click_tracking(api_client, seeded_db):
    ads = api_client.get("/api/v1/monetisation/ads/")
    assert ads.status_code == 200
    assert len(ads.data) >= 2

    click = api_client.post("/api/v1/monetisation/affiliates/recommended-african-tech-book/click/")
    assert click.status_code == 200
    assert click.data["clicks"] >= 85
    assert "commission" in click.data["disclosure_text"].lower()
