import uuid
from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class AIProvider(TimeStampedModel):
    PROVIDER_GEMINI = "gemini"
    PROVIDER_GROQ = "groq"
    PROVIDER_OLLAMA = "ollama"

    PROVIDER_CHOICES = [
        (PROVIDER_GEMINI, "Google Gemini"),
        (PROVIDER_GROQ, "Groq"),
        (PROVIDER_OLLAMA, "Ollama (Local)"),
    ]

    slug = models.SlugField(max_length=40, unique=True, choices=PROVIDER_CHOICES)
    name = models.CharField(max_length=100)
    role_description = models.CharField(max_length=255, blank=True)
    model_name = models.CharField(max_length=120)
    base_url = models.URLField(max_length=500, blank=True)
    api_key_env_var = models.CharField(
        max_length=80,
        blank=True,
        help_text="Name of environment variable holding the API key. Keys are never stored in DB.",
    )
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    priority = models.PositiveSmallIntegerField(default=1, help_text="Lower number = higher fallback priority")
    max_tokens = models.PositiveIntegerField(default=4096)
    temperature = models.FloatField(default=0.7)
    rate_limit_per_minute = models.PositiveIntegerField(default=15)
    monthly_token_budget = models.PositiveIntegerField(default=1000000)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["priority", "name"]

    def __str__(self):
        return f"{self.name} ({self.model_name})"


class AIUsageLog(TimeStampedModel):
    TASK_CHOICES = [
        ("topic_discovery", "Topic Discovery"),
        ("research", "Research Assistant"),
        ("article_generation", "Article Generation"),
        ("social_content", "Social Media Generation"),
        ("seo_generation", "SEO Generation"),
        ("rewrite", "Rewriting & Summarisation"),
    ]
    STATUS_CHOICES = [
        ("success", "Success"),
        ("failed", "Failed"),
        ("rate_limited", "Rate Limited"),
        ("fallback", "Fallback Used"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey(
        AIProvider, on_delete=models.SET_NULL, null=True, blank=True, related_name="usage_logs"
    )
    provider_slug = models.CharField(max_length=40, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_usage_logs"
    )
    task_type = models.CharField(max_length=40, choices=TASK_CHOICES, db_index=True)
    model_name = models.CharField(max_length=120, blank=True)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="success", db_index=True)
    error_message = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["provider_slug", "created_at"]),
            models.Index(fields=["task_type", "status"]),
        ]
