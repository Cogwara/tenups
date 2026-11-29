import uuid
from django.conf import settings
from django.db import models
from django.utils.text import slugify

from apps.core.models import TimeStampedModel


class Category(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=60, blank=True, default="globe")
    color = models.CharField(max_length=20, default="#F97316")
    cover_image_url = models.URLField(max_length=600, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=True)
    meta_title = models.CharField(max_length=160, blank=True)
    meta_description = models.CharField(max_length=320, blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["display_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Subcategory(TimeStampedModel):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="subcategories")
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, db_index=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Subcategories"
        unique_together = ("category", "slug")
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.category.name} / {self.name}"


class Tag(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class TopicIdea(TimeStampedModel):
    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ]
    STATUS_CHOICES = [
        ("new", "New"),
        ("saved", "Saved"),
        ("researching", "Researching"),
        ("in_production", "In Production"),
        ("published", "Published"),
        ("rejected", "Rejected"),
    ]
    REGION_CHOICES = [
        ("global", "Global"),
        ("africa", "Africa"),
        ("nigeria", "Nigeria"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    topic = models.CharField(max_length=255)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="topic_ideas"
    )
    description = models.TextField(blank=True)
    target_audience = models.CharField(max_length=160, blank=True, default="Global curious readers")
    search_intent = models.CharField(max_length=120, blank=True, default="Informational / Discovery")
    trend_score = models.PositiveSmallIntegerField(default=50)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new", db_index=True)
    region_focus = models.CharField(max_length=20, choices=REGION_CHOICES, default="global")
    topic_type = models.CharField(max_length=40, default="trending")
    seo_headlines = models.JSONField(default=list, blank=True)
    suggested_date = models.DateField(null=True, blank=True)
    suggested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="suggested_topics",
    )
    suggester_name = models.CharField(max_length=120, blank=True)
    suggester_email = models.EmailField(blank=True)
    is_reader_suggestion = models.BooleanField(default=False)

    class Meta:
        ordering = ["-trend_score", "-created_at"]

    def __str__(self):
        return self.topic


class ResearchReport(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    topic_idea = models.ForeignKey(
        TopicIdea, on_delete=models.SET_NULL, null=True, blank=True, related_name="research_reports"
    )
    title = models.CharField(max_length=255)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="research_reports"
    )
    ranking_criteria = models.TextField(blank=True)
    research_questions = models.JSONField(default=list, blank=True)
    summary = models.TextField(blank=True)
    findings = models.JSONField(default=list, blank=True)
    conflicting_data = models.JSONField(default=list, blank=True)
    extracted_statistics = models.JSONField(default=list, blank=True)
    missing_evidence = models.JSONField(default=list, blank=True)
    sources = models.JSONField(default=list, blank=True)
    accessed_date = models.DateField(null=True, blank=True)
    human_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_research_reports",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_research_reports",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Article(TimeStampedModel):
    TYPE_TOP_10 = "top_10"
    TYPE_TOP_20 = "top_20"
    TYPE_RANKED_LIST = "ranked_list"
    TYPE_COMPARISON = "comparison"
    TYPE_FACTS = "facts"
    TYPE_EXPLAINER = "explainer"
    TYPE_DISCOVERY = "discovery"
    TYPE_EDITORIAL = "editorial"

    ARTICLE_TYPE_CHOICES = [
        (TYPE_TOP_10, "Top 10"),
        (TYPE_TOP_20, "Top 20"),
        (TYPE_RANKED_LIST, "Ranked List"),
        (TYPE_COMPARISON, "Comparison"),
        (TYPE_FACTS, "Facts"),
        (TYPE_EXPLAINER, "Explainer"),
        (TYPE_DISCOVERY, "Discovery"),
        (TYPE_EDITORIAL, "Editorial"),
    ]

    STATUS_DRAFT = "draft"
    STATUS_AI_GENERATED = "ai_generated"
    STATUS_UNDER_REVIEW = "under_review"
    STATUS_APPROVED = "approved"
    STATUS_SCHEDULED = "scheduled"
    STATUS_PUBLISHED = "published"
    STATUS_ARCHIVED = "archived"

    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_AI_GENERATED, "AI Generated"),
        (STATUS_UNDER_REVIEW, "Under Review"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_SCHEDULED, "Scheduled"),
        (STATUS_PUBLISHED, "Published"),
        (STATUS_ARCHIVED, "Archived"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, db_index=True)
    subtitle = models.CharField(max_length=360, blank=True)
    article_type = models.CharField(
        max_length=30, choices=ARTICLE_TYPE_CHOICES, default=TYPE_TOP_10, db_index=True
    )
    introduction = models.TextField(blank=True)
    content = models.TextField(blank=True)
    conclusion = models.TextField(blank=True)
    ranking_criteria = models.TextField(blank=True)

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="articles")
    subcategory = models.ForeignKey(
        Subcategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="articles"
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="articles")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="articles"
    )

    featured_image = models.URLField(max_length=600, blank=True)
    featured_image_alt = models.CharField(max_length=255, blank=True)
    featured_image_credit = models.CharField(max_length=255, blank=True)
    thumbnail = models.URLField(max_length=600, blank=True)
    media_asset = models.ForeignKey(
        "media_library.MediaAsset",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )

    # SEO fields
    seo_title = models.CharField(max_length=160, blank=True)
    meta_description = models.CharField(max_length=320, blank=True)
    keywords = models.JSONField(default=list, blank=True)
    canonical_url = models.URLField(max_length=600, blank=True)

    # Editorial workflow
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True
    )
    is_featured = models.BooleanField(default=False, db_index=True)
    is_editors_pick = models.BooleanField(default=False, db_index=True)
    is_trending = models.BooleanField(default=False, db_index=True)
    is_demo_content = models.BooleanField(default=False)
    is_sponsored = models.BooleanField(default=False)
    sponsor_name = models.CharField(max_length=150, blank=True)
    allow_reader_voting = models.BooleanField(default=True)
    allow_comments = models.BooleanField(default=True)

    # AI metadata (never auto-published)
    ai_generated = models.BooleanField(default=False)
    ai_provider_used = models.CharField(max_length=60, blank=True)
    research_report = models.ForeignKey(
        ResearchReport, on_delete=models.SET_NULL, null=True, blank=True, related_name="articles"
    )
    social_content = models.JSONField(default=dict, blank=True)

    # Approval & Scheduling
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_articles",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    scheduled_for = models.DateTimeField(null=True, blank=True, db_index=True)

    # Metrics
    reading_time = models.PositiveSmallIntegerField(default=5, help_text="Estimated minutes")
    views = models.PositiveIntegerField(default=0, db_index=True)
    likes = models.PositiveIntegerField(default=0)
    shares = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "-published_at"]),
            models.Index(fields=["category", "status", "-published_at"]),
            models.Index(fields=["is_featured", "status"]),
            models.Index(fields=["is_trending", "status", "-views"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:250] or f"article-{uuid.uuid4().hex[:8]}"
            slug = base_slug
            counter = 1
            while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        if not self.thumbnail and self.featured_image:
            self.thumbnail = self.featured_image
        if not self.seo_title:
            self.seo_title = self.title[:160]
        if not self.meta_description:
            self.meta_description = (self.subtitle or self.introduction or self.title)[:300]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ArticleSection(TimeStampedModel):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="sections")
    heading = models.CharField(max_length=255)
    body = models.TextField()
    order = models.PositiveIntegerField(default=0)
    image_url = models.URLField(max_length=600, blank=True)
    image_alt = models.CharField(max_length=255, blank=True)
    image_credit = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.article.title} - {self.heading}"


class RankingItem(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="ranking_items")
    number = models.PositiveSmallIntegerField(db_index=True, help_text="Rank position (1-10 or 1-20)")
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True)
    image = models.URLField(max_length=600, blank=True)
    image_alt = models.CharField(max_length=255, blank=True)
    image_credit = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    key_facts = models.JSONField(default=list, blank=True)
    supporting_stats = models.JSONField(default=dict, blank=True)
    source_name = models.CharField(max_length=200, blank=True)
    source = models.URLField(max_length=600, blank=True)
    accessed_date = models.DateField(null=True, blank=True)
    is_sponsored_item = models.BooleanField(default=False)

    class Meta:
        ordering = ["-number"]  # Countdown from 10 to 1 by default
        unique_together = ("article", "number")
        indexes = [
            models.Index(fields=["article", "number"]),
        ]

    def __str__(self):
        return f"#{self.number} {self.title} ({self.article.slug})"


class ArticleSource(TimeStampedModel):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="sources")
    ranking_item = models.ForeignKey(
        RankingItem, on_delete=models.SET_NULL, null=True, blank=True, related_name="citations"
    )
    title = models.CharField(max_length=255)
    publisher = models.CharField(max_length=200, blank=True)
    url = models.URLField(max_length=600)
    published_date = models.DateField(null=True, blank=True)
    accessed_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    is_authoritative = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.title} ({self.publisher})"


class ArticleRevision(TimeStampedModel):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="revisions")
    version_number = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=360, blank=True)
    introduction = models.TextField(blank=True)
    content = models.TextField(blank=True)
    status_at_revision = models.CharField(max_length=20, blank=True)
    ranking_snapshot = models.JSONField(default=list, blank=True)
    change_summary = models.CharField(max_length=300, blank=True)
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="article_revisions",
    )

    class Meta:
        ordering = ["-version_number", "-created_at"]
        unique_together = ("article", "version_number")

    def __str__(self):
        return f"{self.article.slug} v{self.version_number}"


class PublishingSchedule(TimeStampedModel):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("published", "Published"),
        ("cancelled", "Cancelled"),
        ("failed", "Failed"),
    ]

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="schedules")
    scheduled_for = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending", db_index=True)
    notes = models.TextField(blank=True)
    scheduled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scheduled_publications",
    )
    executed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["scheduled_for"]

    def __str__(self):
        return f"{self.article.title} @ {self.scheduled_for}"
