import math
import uuid
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.analytics.models import SearchQueryLog
from apps.analytics.services import log_audit
from apps.content.models import (
    Article,
    ArticleRevision,
    ArticleSource,
    Category,
    PublishingSchedule,
    RankingItem,
    Tag,
)
from apps.engagement.models import Notification


def calculate_reading_time(article: Article, ranking_items_data=None) -> int:
    parts = [article.introduction or "", article.content or "", article.conclusion or ""]
    if ranking_items_data is not None:
        for item in ranking_items_data:
            parts.append(item.get("title", ""))
            parts.append(item.get("description", ""))
    else:
        for item in article.ranking_items.all():
            parts.append(item.title)
            parts.append(item.description)
    words = len(" ".join(parts).split())
    return max(2, math.ceil(words / 220))


def _snapshot_rankings(article: Article) -> list:
    return list(
        article.ranking_items.order_by("-number").values(
            "number", "title", "subtitle", "description", "source_name", "source"
        )
    )


def create_revision(article: Article, user, change_summary: str = "") -> ArticleRevision:
    last = article.revisions.order_by("-version_number").first()
    next_version = (last.version_number + 1) if last else 1
    return ArticleRevision.objects.create(
        article=article,
        version_number=next_version,
        title=article.title,
        subtitle=article.subtitle,
        introduction=article.introduction,
        content=article.content,
        status_at_revision=article.status,
        ranking_snapshot=_snapshot_rankings(article),
        change_summary=change_summary or f"Revision v{next_version}",
        edited_by=user if getattr(user, "is_authenticated", False) else None,
    )


@transaction.atomic
def create_or_update_article(validated_data: dict, user, instance: Article = None, request=None) -> Article:
    tag_names = validated_data.pop("tag_names", None)
    ranking_items_data = validated_data.pop("ranking_items", None)
    sources_data = validated_data.pop("sources", None)
    change_summary = validated_data.pop("change_summary", "")

    # Guardrail: non-publishers cannot directly set status to published
    requested_status = validated_data.get("status")
    if requested_status == Article.STATUS_PUBLISHED and not user.can_publish():
        raise ValidationError(
            {"status": "Only Editors or Administrators can publish articles directly. Submit for review instead."}
        )

    if instance is None:
        validated_data.setdefault("author", user)
        if validated_data.get("status") == Article.STATUS_PUBLISHED:
            validated_data["published_at"] = timezone.now()
            validated_data["approved_by"] = user
            validated_data["approved_at"] = timezone.now()
        article = Article.objects.create(**validated_data)
        action = "article_create"
    else:
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if instance.status == Article.STATUS_PUBLISHED and not instance.published_at:
            instance.published_at = timezone.now()
        instance.save()
        article = instance
        action = "article_update"

    if tag_names is not None:
        tags = [Tag.objects.get_or_create(name=name.strip())[0] for name in tag_names if name.strip()]
        article.tags.set(tags)

    if ranking_items_data is not None:
        article.ranking_items.all().delete()
        for item in ranking_items_data:
            RankingItem.objects.create(article=article, **item)

    if sources_data is not None:
        article.sources.all().delete()
        for src in sources_data:
            ArticleSource.objects.create(article=article, **src)

    article.reading_time = calculate_reading_time(article, ranking_items_data)
    article.save(update_fields=["reading_time", "updated_at"])

    create_revision(article, user, change_summary or f"{'Created' if instance is None else 'Updated'} article")
    log_audit(user, action, "Article", str(article.id), f"{action}: {article.title}", request=request)
    return article


@transaction.atomic
def approve_article(article: Article, editor, request=None) -> Article:
    article.status = Article.STATUS_APPROVED
    article.approved_by = editor
    article.approved_at = timezone.now()
    article.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    create_revision(article, editor, "Approved for publication")
    if article.author:
        Notification.objects.create(
            user=article.author,
            event_type="article_approved",
            title=f"Article approved: {article.title[:100]}",
            message="Your article passed editorial review and is approved for publishing.",
            link_url=f"/admin/articles/{article.id}",
        )
    log_audit(editor, "article_approve", "Article", str(article.id), f"Approved {article.title}", request=request)
    return article


@transaction.atomic
def publish_article(article: Article, editor, request=None) -> Article:
    if article.ai_generated and not article.approved_by and article.status == Article.STATUS_AI_GENERATED:
        # Editor publishing explicitly acts as human editorial sign-off, recorded in audit trail
        article.approved_by = editor
        article.approved_at = timezone.now()

    now = timezone.now()
    article.status = Article.STATUS_PUBLISHED
    article.published_at = article.published_at or now
    if not article.approved_by:
        article.approved_by = editor
        article.approved_at = now
    article.save(update_fields=["status", "published_at", "approved_by", "approved_at", "updated_at"])
    create_revision(article, editor, "Published article")

    # Notify followers of this category (bounded batch for performance)
    followers = article.category.followers.select_related("user")[:200]
    notifs = [
        Notification(
            user=profile.user,
            event_type="followed_category_article",
            title=f"New in {article.category.name}: {article.title[:110]}",
            message=article.subtitle or article.introduction[:180],
            link_url=f"/article/{article.slug}",
        )
        for profile in followers
    ]
    if notifs:
        Notification.objects.bulk_create(notifs)

    log_audit(editor, "article_publish", "Article", str(article.id), f"Published {article.title}", request=request)
    return article


@transaction.atomic
def schedule_article(article: Article, editor, scheduled_for, notes: str = "", request=None) -> PublishingSchedule:
    if scheduled_for <= timezone.now():
        raise ValidationError({"scheduled_for": "Scheduled time must be in the future."})

    article.status = Article.STATUS_SCHEDULED
    article.scheduled_for = scheduled_for
    if not article.approved_by:
        article.approved_by = editor
        article.approved_at = timezone.now()
    article.save(update_fields=["status", "scheduled_for", "approved_by", "approved_at", "updated_at"])

    PublishingSchedule.objects.filter(article=article, status="pending").update(status="cancelled")
    sched = PublishingSchedule.objects.create(
        article=article,
        scheduled_for=scheduled_for,
        notes=notes,
        scheduled_by=editor,
        status="pending",
    )
    if article.author:
        Notification.objects.create(
            user=article.author,
            event_type="article_scheduled",
            title=f"Article scheduled: {article.title[:100]}",
            message=f"Scheduled for publication on {scheduled_for.isoformat()}.",
            link_url=f"/admin/articles/{article.id}",
        )
    log_audit(
        editor,
        "article_schedule",
        "Article",
        str(article.id),
        f"Scheduled {article.title} for {scheduled_for.isoformat()}",
        request=request,
    )
    return sched


@transaction.atomic
def duplicate_article(article: Article, user, request=None) -> Article:
    copy = Article.objects.create(
        title=f"{article.title} (Copy)",
        slug=f"{article.slug[:220]}-copy-{uuid.uuid4().hex[:6]}",
        subtitle=article.subtitle,
        article_type=article.article_type,
        introduction=article.introduction,
        content=article.content,
        conclusion=article.conclusion,
        ranking_criteria=article.ranking_criteria,
        category=article.category,
        subcategory=article.subcategory,
        author=user,
        featured_image=article.featured_image,
        featured_image_alt=article.featured_image_alt,
        featured_image_credit=article.featured_image_credit,
        thumbnail=article.thumbnail,
        seo_title=article.seo_title,
        meta_description=article.meta_description,
        keywords=article.keywords,
        status=Article.STATUS_DRAFT,
        is_demo_content=article.is_demo_content,
        reading_time=article.reading_time,
    )
    copy.tags.set(article.tags.all())
    for item in article.ranking_items.all():
        RankingItem.objects.create(
            article=copy,
            number=item.number,
            title=item.title,
            subtitle=item.subtitle,
            image=item.image,
            image_alt=item.image_alt,
            image_credit=item.image_credit,
            description=item.description,
            key_facts=item.key_facts,
            supporting_stats=item.supporting_stats,
            source_name=item.source_name,
            source=item.source,
            accessed_date=item.accessed_date,
        )
    for src in article.sources.all():
        ArticleSource.objects.create(
            article=copy,
            title=src.title,
            publisher=src.publisher,
            url=src.url,
            published_date=src.published_date,
            accessed_date=src.accessed_date,
            notes=src.notes,
            is_authoritative=src.is_authoritative,
        )
    create_revision(copy, user, f"Duplicated from {article.slug}")
    log_audit(user, "article_duplicate", "Article", str(copy.id), f"Duplicated {article.title}", request=request)
    return copy


def perform_global_search(query: str, category_slug: str = "", article_type: str = "", date_from: str = "", user=None):
    articles_qs = (
        Article.objects.filter(status=Article.STATUS_PUBLISHED)
        .select_related("category", "author", "author__profile")
        .prefetch_related("tags")
    )

    if query:
        articles_qs = articles_qs.filter(
            Q(title__icontains=query)
            | Q(subtitle__icontains=query)
            | Q(introduction__icontains=query)
            | Q(category__name__icontains=query)
            | Q(tags__name__icontains=query)
            | Q(ranking_items__title__icontains=query)
        ).distinct()

    if category_slug:
        articles_qs = articles_qs.filter(category__slug=category_slug)
    if article_type:
        articles_qs = articles_qs.filter(article_type=article_type)
    if date_from:
        articles_qs = articles_qs.filter(published_at__date__gte=date_from)

    categories_qs = Category.objects.filter(
        Q(name__icontains=query) | Q(description__icontains=query)
    )[:5] if query else Category.objects.none()

    tags_qs = Tag.objects.filter(name__icontains=query)[:8] if query else Tag.objects.none()

    trending_searches = list(
        SearchQueryLog.objects.values("query")
        .annotate(count=Count("id"))
        .order_by("-count")[:8]
        .values_list("query", flat=True)
    )

    if query and len(query.strip()) >= 2:
        SearchQueryLog.objects.create(
            query=query.strip()[:200],
            results_count=articles_qs.count(),
            category_slug=category_slug,
            article_type=article_type,
            user=user if getattr(user, "is_authenticated", False) else None,
        )

    autocomplete = list(articles_qs.values_list("title", flat=True)[:6])

    return {
        "articles_qs": articles_qs.order_by("-views", "-published_at"),
        "categories_qs": categories_qs,
        "tags_qs": tags_qs,
        "autocomplete": autocomplete,
        "trending_searches": trending_searches,
    }
