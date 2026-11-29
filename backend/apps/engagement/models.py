import uuid
from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Comment(TimeStampedModel):
    STATUS_CHOICES = [
        ("published", "Published"),
        ("pending", "Pending Review"),
        ("flagged", "Flagged"),
        ("hidden", "Hidden"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey("content.Article", on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comments",
    )
    guest_name = models.CharField(max_length=100, blank=True)
    guest_email = models.EmailField(blank=True)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="replies"
    )
    body = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="published", db_index=True)
    is_correction_feedback = models.BooleanField(default=False)
    likes_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["article", "status", "-created_at"]),
        ]

    def __str__(self):
        return f"Comment on {self.article.slug}"


class ArticleLike(TimeStampedModel):
    article = models.ForeignKey("content.Article", on_delete=models.CASCADE, related_name="article_likes")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="liked_articles"
    )

    class Meta:
        unique_together = ("article", "user")


class SavedArticle(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey("content.Article", on_delete=models.CASCADE, related_name="saved_by")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_articles"
    )
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ("article", "user")
        ordering = ["-created_at"]


class ReadingHistory(TimeStampedModel):
    article = models.ForeignKey("content.Article", on_delete=models.CASCADE, related_name="reading_history")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reading_history"
    )
    progress_percent = models.PositiveSmallIntegerField(default=0)
    last_read_at = models.DateTimeField(auto_now=True, db_index=True)
    read_count = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ("article", "user")
        ordering = ["-last_read_at"]
        verbose_name_plural = "Reading histories"


class ArticleShare(TimeStampedModel):
    PLATFORM_CHOICES = [
        ("copy", "Copy Link"),
        ("x", "X / Twitter"),
        ("facebook", "Facebook"),
        ("whatsapp", "WhatsApp"),
        ("linkedin", "LinkedIn"),
        ("email", "Email"),
        ("mobile_share", "Mobile Native Share"),
    ]

    article = models.ForeignKey("content.Article", on_delete=models.CASCADE, related_name="article_shares")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="shares"
    )
    platform = models.CharField(max_length=30, choices=PLATFORM_CHOICES, default="copy")
    ip_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["-created_at"]


class ReaderVote(TimeStampedModel):
    """
    Reader votes on eligible ranking entries.
    Always strictly separated from TENUPS editorial rankings.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey("content.Article", on_delete=models.CASCADE, related_name="reader_votes")
    ranking_item = models.ForeignKey(
        "content.RankingItem", on_delete=models.CASCADE, related_name="reader_votes"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reader_votes",
    )
    voter_fingerprint = models.CharField(max_length=128, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["article", "voter_fingerprint"],
                name="unique_reader_vote_per_article_fingerprint",
            )
        ]


class NewsletterSubscriber(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    name = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_verified = models.BooleanField(default=True)
    preferences = models.JSONField(default=dict, blank=True)
    unsubscribe_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)
    source = models.CharField(max_length=60, default="website")

    class Meta:
        ordering = ["-subscribed_at"]

    def __str__(self):
        return self.email


class NewsletterCampaign(TimeStampedModel):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("scheduled", "Scheduled"),
        ("sent", "Sent"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    preview_text = models.CharField(max_length=300, blank=True)
    body_html = models.TextField()
    body_text = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    scheduled_for = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    recipient_count = models.PositiveIntegerField(default=0)
    is_sponsored = models.BooleanField(default=False)
    sponsor_name = models.CharField(max_length=150, blank=True)
    sponsor_url = models.URLField(max_length=600, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="newsletter_campaigns",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Notification(TimeStampedModel):
    CHANNEL_CHOICES = [
        ("email", "Email"),
        ("web", "Web Notification"),
        ("mobile_push", "Mobile Push"),
    ]
    EVENT_CHOICES = [
        ("article_published", "New article published"),
        ("followed_category_article", "New article in followed category"),
        ("newsletter_published", "Newsletter published"),
        ("comment_received", "Comment received"),
        ("article_approved", "Article approved"),
        ("article_scheduled", "Article scheduled"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    event_type = models.CharField(max_length=50, choices=EVENT_CHOICES, db_index=True)
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default="web")
    title = models.CharField(max_length=200)
    message = models.TextField()
    link_url = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
