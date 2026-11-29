from datetime import timedelta
import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.content.models import Article, Category
from tests.conftest import auth_client


@pytest.mark.django_db
def test_public_visitor_can_browse_without_registering(api_client, seeded_db):
    # Homepage / lists
    assert api_client.get("/api/v1/articles/").status_code == 200
    assert api_client.get("/api/v1/articles/featured/").status_code == 200
    assert api_client.get("/api/v1/articles/trending/").status_code == 200
    assert api_client.get("/api/v1/articles/popular/").status_code == 200
    assert api_client.get("/api/v1/articles/latest/").status_code == 200

    cats = api_client.get("/api/v1/categories/")
    assert cats.status_code == 200
    assert len(cats.data) == 12

    # Article detail increments views & returns 10-to-1 ranking items + sources
    slug = "top-10-fastest-growing-tech-startup-hubs-in-africa"
    detail = api_client.get(f"/api/v1/articles/{slug}/")
    assert detail.status_code == 200
    assert len(detail.data["ranking_items"]) == 10
    assert detail.data["ranking_items"][0]["number"] == 10
    assert detail.data["ranking_items"][-1]["number"] == 1
    assert len(detail.data["sources"]) >= 1

    # Related articles & category filter & search
    item_detail = api_client.get(f"/api/v1/articles/{slug}/items/1/")
    assert item_detail.status_code == 200
    assert item_detail.data["item"]["number"] == 1
    assert item_detail.data["article"]["slug"] == slug
    assert len(item_detail.data["navigation"]["all_ranks"]) == 10
    assert api_client.get(f"/api/v1/articles/{slug}/items/99/").status_code == 404

    assert api_client.get(f"/api/v1/articles/related/{slug}/").status_code == 200
    cat_arts = api_client.get("/api/v1/categories/nigeria/articles/")
    assert cat_arts.status_code == 200
    assert cat_arts.data["count"] >= 1

    search = api_client.get("/api/v1/search/?q=Nigeria&category=nigeria")
    assert search.status_code == 200
    assert search.data["total_articles"] >= 1
    assert isinstance(search.data["trending_searches"], list)


@pytest.mark.django_db
def test_rbac_and_editorial_workflow(seeded_db):
    reader_client = auth_client(seeded_db["reader"])
    author_client = auth_client(seeded_db["author"])
    editor_client = auth_client(seeded_db["editor"])

    # Reader denied admin access
    assert reader_client.get("/api/v1/admin/dashboard/").status_code == 403
    assert reader_client.get("/api/v1/admin/articles/").status_code == 403

    # Author cannot directly publish
    cat = Category.objects.get(slug="technology")
    res_direct = author_client.post(
        "/api/v1/admin/articles/",
        {
            "title": "Top 10 Open Source Tools for Developers",
            "category_id": cat.id,
            "status": "published",
            "introduction": "Testing publish guardrail.",
        },
        format="json",
    )
    assert res_direct.status_code == 400

    # Author creates a Draft with ranking items and sources
    res_draft = author_client.post(
        "/api/v1/admin/articles/",
        {
            "title": "Top 10 Open Source Tools for African Developers",
            "category_id": cat.id,
            "status": "draft",
            "introduction": "Researched overview of open-source developer tools.",
            "ranking_items": [
                {
                    "number": 2,
                    "title": "PostgreSQL",
                    "description": "Reliable open-source relational database.",
                    "key_facts": ["ACID compliant"],
                    "source_name": "PostgreSQL Docs",
                    "source": "https://www.postgresql.org/",
                },
                {
                    "number": 1,
                    "title": "Linux",
                    "description": "Powers the global cloud infrastructure.",
                    "key_facts": ["Open-source kernel"],
                    "source_name": "Linux Foundation",
                    "source": "https://www.linuxfoundation.org/",
                },
            ],
            "sources": [
                {"title": "PostgreSQL Official", "publisher": "PGDG", "url": "https://www.postgresql.org/"}
            ],
        },
        format="json",
    )
    assert res_draft.status_code == 201
    article_id = res_draft.data["id"]

    # Author cannot approve or publish
    assert author_client.post(f"/api/v1/admin/articles/{article_id}/approve/").status_code == 403
    assert author_client.post(f"/api/v1/admin/articles/{article_id}/publish/").status_code == 403

    # Editor approves, schedules, and publishes
    app_res = editor_client.post(f"/api/v1/admin/articles/{article_id}/approve/")
    assert app_res.status_code == 200
    assert app_res.data["status"] == "approved"

    future_dt = (timezone.now() + timedelta(days=2)).isoformat()
    sched_res = editor_client.post(
        f"/api/v1/admin/articles/{article_id}/schedule/",
        {"scheduled_for": future_dt, "notes": "Prime morning slot"},
        format="json",
    )
    assert sched_res.status_code == 200
    assert sched_res.data["status"] == "pending"

    pub_res = editor_client.post(f"/api/v1/admin/articles/{article_id}/publish/")
    assert pub_res.status_code == 200
    assert pub_res.data["status"] == "published"

    # Revisions recorded
    rev_res = editor_client.get(f"/api/v1/admin/articles/{article_id}/revisions/")
    assert rev_res.status_code == 200
    assert len(rev_res.data) >= 3

    # Duplicate article
    dup_res = author_client.post(f"/api/v1/admin/articles/{article_id}/duplicate/")
    assert dup_res.status_code == 201
    assert dup_res.data["status"] == "draft"
    assert len(dup_res.data["ranking_items"]) == 2


@pytest.mark.django_db
def test_scheduled_publish_command(seeded_db):
    article = Article.objects.get(slug="top-10-nigerian-universities-producing-global-tech-founders")
    sched = article.schedules.first()
    sched.scheduled_for = timezone.now() - timedelta(minutes=5)
    sched.save()
    call_command("publish_scheduled_articles")
    article.refresh_from_db()
    assert article.status == Article.STATUS_PUBLISHED
