from django.contrib import admin

from apps.accounts.models import Role, User, UserProfile
from apps.ai_engine.models import AIProvider, AIUsageLog
from apps.analytics.models import AuditLog, SearchQueryLog
from apps.content.models import (
    Article,
    ArticleRevision,
    ArticleSection,
    ArticleSource,
    Category,
    PublishingSchedule,
    RankingItem,
    ResearchReport,
    Subcategory,
    Tag,
    TopicIdea,
)
from apps.engagement.models import (
    ArticleLike,
    ArticleShare,
    Comment,
    NewsletterCampaign,
    NewsletterSubscriber,
    Notification,
    ReaderVote,
    ReadingHistory,
    SavedArticle,
)
from apps.media_library.models import MediaAsset
from apps.monetisation.models import Advertisement, AffiliateLink, SponsoredCampaign

for model in [
    Role,
    User,
    UserProfile,
    Category,
    Subcategory,
    Tag,
    Article,
    ArticleSection,
    RankingItem,
    ArticleSource,
    ArticleRevision,
    TopicIdea,
    ResearchReport,
    PublishingSchedule,
    MediaAsset,
    Comment,
    ArticleLike,
    SavedArticle,
    ReadingHistory,
    ArticleShare,
    ReaderVote,
    NewsletterSubscriber,
    NewsletterCampaign,
    Notification,
    AIProvider,
    AIUsageLog,
    Advertisement,
    SponsoredCampaign,
    AffiliateLink,
    AuditLog,
    SearchQueryLog,
]:
    try:
        admin.site.register(model)
    except admin.sites.AlreadyRegistered:
        pass
