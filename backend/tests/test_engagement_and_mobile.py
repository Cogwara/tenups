import pytest

from apps.content.models import Article
from tests.conftest import auth_client


@pytest.mark.django_db
def test_reader_saved_history_likes_comments_and_voting(api_client, seeded_db):
    reader_client = auth_client(seeded_db["reader"])
    article = Article.objects.filter(status=Article.STATUS_PUBLISHED).first()
    first_item = article.ranking_items.first()

    # View article records reading history
    view_res = reader_client.get(f"/api/v1/articles/{article.slug}/")
    assert view_res.status_code == 200

    hist = reader_client.get("/api/v1/reader/history/")
    assert hist.status_code == 200
    assert hist.data["count"] >= 1

    # Save & delete saved article
    save_res = reader_client.post("/api/v1/reader/saved/", {"article_id": str(article.id)}, format="json")
    assert save_res.status_code == 201
    saved_id = save_res.data["id"]

    saved_list = reader_client.get("/api/v1/reader/saved/")
    assert saved_list.status_code == 200
    assert len(saved_list.data) == 1

    del_res = reader_client.delete(f"/api/v1/reader/saved/{saved_id}/")
    assert del_res.status_code == 204

    # Like toggle
    like1 = reader_client.post(f"/api/v1/articles/{article.id}/like/")
    assert like1.status_code == 200
    assert like1.data["liked"] is True

    # Share
    share_res = api_client.post(f"/api/v1/articles/{article.id}/share/", {"platform": "mobile_share"}, format="json")
    assert share_res.status_code == 201

    # Comment
    c_res = reader_client.post(
        f"/api/v1/articles/{article.id}/comments/",
        {"body": "Great researched list!"},
        format="json",
    )
    assert c_res.status_code == 201

    # Reader vote (allowed once, duplicate blocked with 409)
    v1 = reader_client.post(
        "/api/v1/reader/votes/",
        {"article_id": str(article.id), "ranking_item_id": str(first_item.id)},
        format="json",
    )
    assert v1.status_code == 201
    assert "separate from TENUPS editorial ranking" in v1.data["notice"]

    v2 = reader_client.post(
        "/api/v1/reader/votes/",
        {"article_id": str(article.id), "ranking_item_id": str(first_item.id)},
        format="json",
    )
    assert v2.status_code == 409

    # Newsletter subscribe & unsubscribe
    sub = api_client.post("/api/v1/newsletter/subscribe/", {"email": "mobileuser@tenups.test", "name": "Kola"}, format="json")
    assert sub.status_code == 201
    unsub = api_client.post("/api/v1/newsletter/unsubscribe/", {"email": "mobileuser@tenups.test"}, format="json")
    assert unsub.status_code == 200

    # Reader topic suggestion
    sugg = api_client.post(
        "/api/v1/topics/suggest/",
        {"topic": "Top 10 African Film Directors", "category_slug": "entertainment", "suggester_name": "Kola"},
        format="json",
    )
    assert sugg.status_code == 201
    assert sugg.data["is_reader_suggestion"] is True


@pytest.mark.django_db
def test_mobile_api_compatibility_profile_and_health(api_client, seeded_db):
    # Health check & RSS feed
    health = api_client.get("/api/v1/health/")
    assert health.status_code == 200
    assert health.data["status"] == "healthy"

    rss = api_client.get("/api/v1/rss/")
    assert rss.status_code == 200
    assert b"<rss" in rss.content

    # Mobile client can update push device token & followed categories
    reader_client = auth_client(seeded_db["reader"])
    patch = reader_client.patch(
        "/api/v1/reader/profile/",
        {
            "push_device_token": "ExponentPushToken[demo-token-123]",
            "followed_category_slugs": ["africa", "nigeria", "technology"],
            "preferred_currency": "NGN",
        },
        format="json",
    )
    assert patch.status_code == 200
    assert patch.data["profile"]["push_device_token"] == "ExponentPushToken[demo-token-123]"
    assert set(patch.data["profile"]["followed_category_slugs"]) == {"africa", "nigeria", "technology"}
