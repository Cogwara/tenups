from datetime import timedelta
from django.db.models import Count, Sum
from django.utils import timezone

from apps.ai_engine.models import AIUsageLog
from apps.analytics.models import AuditLog, SearchQueryLog
from apps.content.models import Article, Category
from apps.engagement.models import Comment, NewsletterSubscriber


def get_client_ip(request):
    if not request:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit(user, action, resource_type, resource_id="", summary="", changes=None, request=None):
    AuditLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        summary=summary[:320],
        changes=changes or {},
        ip_address=get_client_ip(request),
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:300] if request else ""),
    )


def get_admin_dashboard_metrics():
    total_articles = Article.objects.count()
    published_articles = Article.objects.filter(status=Article.STATUS_PUBLISHED).count()
    draft_articles = Article.objects.filter(
        status__in=[Article.STATUS_DRAFT, Article.STATUS_AI_GENERATED, Article.STATUS_UNDER_REVIEW]
    ).count()
    scheduled_articles = Article.objects.filter(status=Article.STATUS_SCHEDULED).count()

    agg = Article.objects.aggregate(
        total_views=Sum("views"),
        total_likes=Sum("likes"),
        total_shares=Sum("shares"),
    )
    page_views = agg["total_views"] or 0
    estimated_visitors = int(page_views * 0.68)

    most_popular = list(
        Article.objects.filter(status=Article.STATUS_PUBLISHED)
        .select_related("category")
        .order_by("-views")[:5]
        .values("id", "title", "slug", "views", "likes", "shares", "category__name", "published_at")
    )

    trending_categories = list(
        Category.objects.annotate(
            article_count=Count("articles"),
            total_views=Sum("articles__views"),
        )
        .order_by("-total_views")[:6]
        .values("name", "slug", "color", "article_count", "total_views")
    )

    newsletter_subscribers = NewsletterSubscriber.objects.filter(is_active=True).count()
    ai_agg = AIUsageLog.objects.aggregate(
        total_requests=Count("id"),
        total_tokens=Sum("total_tokens"),
    )
    recent_activities = list(
        AuditLog.objects.select_related("user")[:10].values(
            "id", "action", "resource_type", "summary", "created_at", "user__email"
        )
    )
    recent_comments = Comment.objects.count()

    return {
        "counts": {
            "total_articles": total_articles,
            "published_articles": published_articles,
            "draft_articles": draft_articles,
            "scheduled_articles": scheduled_articles,
            "total_visitors": estimated_visitors,
            "page_views": page_views,
            "total_likes": agg["total_likes"] or 0,
            "total_shares": agg["total_shares"] or 0,
            "newsletter_subscribers": newsletter_subscribers,
            "total_comments": recent_comments,
        },
        "ai_usage": {
            "total_requests": ai_agg["total_requests"] or 0,
            "total_tokens": ai_agg["total_tokens"] or 0,
        },
        "most_popular_articles": most_popular,
        "trending_categories": trending_categories,
        "recent_activities": recent_activities,
    }


def get_detailed_analytics():
    since_30d = timezone.now() - timedelta(days=30)
    top_searches = list(
        SearchQueryLog.objects.values("query")
        .annotate(count=Count("id"))
        .order_by("-count")[:10]
    )
    category_performance = list(
        Category.objects.annotate(
            published_count=Count("articles"),
            views=Sum("articles__views"),
            likes=Sum("articles__likes"),
            shares=Sum("articles__shares"),
        )
        .order_by("-views")
        .values("name", "slug", "published_count", "views", "likes", "shares")
    )
    top_articles = list(
        Article.objects.filter(status=Article.STATUS_PUBLISHED)
        .select_related("category", "author")
        .order_by("-views")[:10]
        .values(
            "id",
            "title",
            "slug",
            "views",
            "likes",
            "shares",
            "reading_time",
            "category__name",
            "published_at",
        )
    )
    new_subscribers_30d = NewsletterSubscriber.objects.filter(
        subscribed_at__gte=since_30d, is_active=True
    ).count()

    return {
        "summary": get_admin_dashboard_metrics()["counts"],
        "new_subscribers_30d": new_subscribers_30d,
        "top_articles": top_articles,
        "category_performance": category_performance,
        "top_search_queries": top_searches,
    }
