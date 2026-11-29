import uuid
from django.db import models

from apps.core.models import TimeStampedModel


class Advertisement(TimeStampedModel):
    NETWORK_CHOICES = [
        ("adsense", "Google AdSense"),
        ("direct", "Direct Display"),
        ("house", "House Promo"),
    ]
    PLACEMENT_CHOICES = [
        ("header_banner", "Header Banner"),
        ("homepage_feed", "Homepage Feed"),
        ("in_article_mid", "In-Article Mid-Content"),
        ("sidebar", "Sidebar"),
        ("footer_banner", "Footer Banner"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160)
    network = models.CharField(max_length=30, choices=NETWORK_CHOICES, default="adsense")
    placement = models.CharField(max_length=40, choices=PLACEMENT_CHOICES, db_index=True)
    ad_unit_code = models.TextField(blank=True)
    image_url = models.URLField(max_length=600, blank=True)
    target_url = models.URLField(max_length=600, blank=True)
    alt_text = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    responsive = models.BooleanField(default=True)
    impressions = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.placement})"


class SponsoredCampaign(TimeStampedModel):
    CURRENCY_CHOICES = [
        ("USD", "USD"),
        ("NGN", "NGN"),
        ("GBP", "GBP"),
        ("EUR", "EUR"),
    ]
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("active", "Active"),
        ("paused", "Paused"),
        ("completed", "Completed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    advertiser_name = models.CharField(max_length=160)
    campaign_name = models.CharField(max_length=200)
    contact_email = models.EmailField(blank=True)
    budget_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=10, choices=CURRENCY_CHOICES, default="USD")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft", db_index=True)
    article = models.ForeignKey(
        "content.Article",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sponsored_campaigns",
    )
    newsletter_campaign = models.ForeignKey(
        "engagement.NewsletterCampaign",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sponsored_campaigns",
    )
    disclosure_label = models.CharField(max_length=120, default="Sponsored Content")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.advertiser_name} - {self.campaign_name}"


class AffiliateLink(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160)
    product_name = models.CharField(max_length=200)
    merchant = models.CharField(max_length=120)
    destination_url = models.URLField(max_length=600)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    article = models.ForeignKey(
        "content.Article",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="affiliate_links",
    )
    ranking_item = models.ForeignKey(
        "content.RankingItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="affiliate_links",
    )
    description = models.TextField(blank=True)
    price_display = models.CharField(max_length=60, blank=True)
    currency = models.CharField(max_length=10, default="USD")
    image_url = models.URLField(max_length=600, blank=True)
    disclosure_text = models.CharField(
        max_length=300,
        default="TENUPS may earn an affiliate commission if you purchase through this link at no extra cost to you.",
    )
    clicks = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.product_name} ({self.merchant})"
