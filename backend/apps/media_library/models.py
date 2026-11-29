import uuid
from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class MediaAsset(TimeStampedModel):
    LICENSE_CHOICES = [
        ("original", "TENUPS Original"),
        ("licensed", "Licensed Stock"),
        ("wikimedia_cc", "Wikimedia Commons / Creative Commons"),
        ("unsplash", "Unsplash License"),
        ("public_domain", "Public Domain"),
        ("press_kit", "Official Press Kit"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    file = models.ImageField(upload_to="uploads/%Y/%m/", blank=True, null=True)
    url = models.URLField(max_length=600, blank=True)
    thumbnail_url = models.URLField(max_length=600, blank=True)
    cloudinary_public_id = models.CharField(max_length=255, blank=True)
    alt_text = models.CharField(max_length=255)
    caption = models.TextField(blank=True)
    attribution = models.CharField(max_length=255, blank=True)
    copyright_info = models.CharField(max_length=255, blank=True)
    license_type = models.CharField(max_length=40, choices=LICENSE_CHOICES, default="licensed")
    source_url = models.URLField(max_length=600, blank=True)
    credit = models.CharField(max_length=200, blank=True)
    folder = models.CharField(max_length=100, default="general", db_index=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    mime_type = models.CharField(max_length=100, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="media_assets",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["folder", "created_at"]),
        ]

    def __str__(self):
        return self.title
