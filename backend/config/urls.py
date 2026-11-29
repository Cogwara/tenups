"""
TENUPS API v1 URL Configuration — Single Source of Truth for Web, Admin, and Mobile clients.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from apps.accounts.views import (
    AdminRoleListView,
    AdminUserDetailView,
    AdminUserListView,
    LoginView,
    LogoutView,
    MeView,
    PasswordResetView,
    PublicAuthorListView,
    RefreshView,
    RegisterView,
)
from apps.ai_engine.views import (
    AdminAIGenerateArticleView,
    AdminAIProviderDetailView,
    AdminAIProviderListCreateView,
    AdminAIResearchView,
    AdminAISocialContentView,
    AdminAITopicsView,
    AdminAIUsageView,
)
from apps.analytics.views import (
    AdminAnalyticsView,
    AdminAuditLogListView,
    AdminDashboardView,
    HealthCheckView,
)
from apps.content.feeds import LatestArticlesFeed
from apps.content.ingest_views import (
    AdminLiveSourcesView,
    AdminPullLiveDataView,
    CronPullLiveDataView,
)
from apps.content.views import (
    AdminArticleApproveView,
    AdminArticleDetailView,
    AdminArticleDuplicateView,
    AdminArticleListCreateView,
    AdminArticlePublishView,
    AdminArticleRevisionsView,
    AdminArticleScheduleView,
    AdminCategoryDetailView,
    AdminCategoryListCreateView,
    AdminPublishingScheduleListView,
    AdminResearchReportDetailView,
    AdminResearchReportListCreateView,
    AdminTagDetailView,
    AdminTagListCreateView,
    AdminTopicIdeaDetailView,
    AdminTopicIdeaListCreateView,
    ArticleDetailView,
    ArticleListView,
    CategoryArticlesView,
    CategoryDetailView,
    CategoryListView,
    FeaturedArticlesView,
    GlobalSearchView,
    LatestArticlesView,
    PopularArticlesView,
    RankingItemDetailView,
    ReaderTopicSuggestView,
    RelatedArticlesView,
    TagListView,
    TrendingArticlesView,
)
from apps.engagement.views import (
    AdminCommentDetailView,
    AdminCommentListView,
    AdminNewsletterCampaignListCreateView,
    AdminNewsletterSubscriberListView,
    ArticleCommentsView,
    ArticleLikeView,
    ArticleShareView,
    NewsletterSubscribeView,
    NewsletterUnsubscribeView,
    ReaderHistoryView,
    ReaderNotificationsView,
    ReaderProfileView,
    ReaderSavedDeleteView,
    ReaderSavedListCreateView,
    ReaderVoteView,
)
from apps.media_library.views import AdminMediaDetailView, AdminMediaListCreateView
from apps.monetisation.views import (
    AdminAdvertisementDetailView,
    AdminAdvertisementListCreateView,
    AdminAffiliateDetailView,
    AdminAffiliateListCreateView,
    AdminSponsoredDetailView,
    AdminSponsoredListCreateView,
    AffiliateClickTrackView,
    PublicAdsView,
)

api_v1_patterns = [
    # Health, RSS & Automated 30-Min Ingestion Cron
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("rss/", LatestArticlesFeed(), name="rss-feed"),
    path("cron/pull-live/", CronPullLiveDataView.as_view(), name="cron-pull-live"),

    # Authentication (JWT with rotation + blacklist)
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/password-reset/", PasswordResetView.as_view(), name="auth-password-reset"),
    path("auth/me/", MeView.as_view(), name="auth-me"),

    # Articles (Public)
    path("articles/", ArticleListView.as_view(), name="article-list"),
    path("articles/trending/", TrendingArticlesView.as_view(), name="article-trending"),
    path("articles/featured/", FeaturedArticlesView.as_view(), name="article-featured"),
    path("articles/popular/", PopularArticlesView.as_view(), name="article-popular"),
    path("articles/latest/", LatestArticlesView.as_view(), name="article-latest"),
    path("articles/related/<slug:slug>/", RelatedArticlesView.as_view(), name="article-related"),
    path("articles/<uuid:article_id>/like/", ArticleLikeView.as_view(), name="article-like"),
    path("articles/<uuid:article_id>/share/", ArticleShareView.as_view(), name="article-share"),
    path("articles/<uuid:article_id>/comments/", ArticleCommentsView.as_view(), name="article-comments"),
    path("articles/<slug:slug>/items/<int:number>/", RankingItemDetailView.as_view(), name="article-item-detail"),
    path("articles/<slug:slug>/", ArticleDetailView.as_view(), name="article-detail"),

    # Categories, Tags, Authors, Search
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("categories/<slug:slug>/", CategoryDetailView.as_view(), name="category-detail"),
    path("categories/<slug:slug>/articles/", CategoryArticlesView.as_view(), name="category-articles"),
    path("tags/", TagListView.as_view(), name="tag-list"),
    path("authors/", PublicAuthorListView.as_view(), name="author-list"),
    path("search/", GlobalSearchView.as_view(), name="global-search"),

    # Reader Account & Voting
    path("reader/profile/", ReaderProfileView.as_view(), name="reader-profile"),
    path("reader/saved/", ReaderSavedListCreateView.as_view(), name="reader-saved"),
    path("reader/saved/<uuid:saved_id>/", ReaderSavedDeleteView.as_view(), name="reader-saved-delete"),
    path("reader/history/", ReaderHistoryView.as_view(), name="reader-history"),
    path("reader/notifications/", ReaderNotificationsView.as_view(), name="reader-notifications"),
    path("reader/votes/", ReaderVoteView.as_view(), name="reader-votes"),
    path("reader/votes/<uuid:article_id>/", ReaderVoteView.as_view(), name="reader-votes-article"),

    # Newsletter & Topic Suggestions
    path("newsletter/subscribe/", NewsletterSubscribeView.as_view(), name="newsletter-subscribe"),
    path("newsletter/unsubscribe/", NewsletterUnsubscribeView.as_view(), name="newsletter-unsubscribe"),
    path("topics/suggest/", ReaderTopicSuggestView.as_view(), name="topic-suggest"),

    # Monetisation (Public)
    path("monetisation/ads/", PublicAdsView.as_view(), name="public-ads"),
    path("monetisation/affiliates/<slug:slug>/click/", AffiliateClickTrackView.as_view(), name="affiliate-click"),

    # Admin Dashboard & Operations
    path("admin/dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    path("admin/analytics/", AdminAnalyticsView.as_view(), name="admin-analytics"),
    path("admin/audit-logs/", AdminAuditLogListView.as_view(), name="admin-audit-logs"),

    # Admin Articles
    path("admin/articles/", AdminArticleListCreateView.as_view(), name="admin-articles"),
    path("admin/articles/<uuid:article_id>/", AdminArticleDetailView.as_view(), name="admin-article-detail"),
    path("admin/articles/<uuid:article_id>/approve/", AdminArticleApproveView.as_view(), name="admin-article-approve"),
    path("admin/articles/<uuid:article_id>/publish/", AdminArticlePublishView.as_view(), name="admin-article-publish"),
    path("admin/articles/<uuid:article_id>/schedule/", AdminArticleScheduleView.as_view(), name="admin-article-schedule"),
    path("admin/articles/<uuid:article_id>/duplicate/", AdminArticleDuplicateView.as_view(), name="admin-article-duplicate"),
    path("admin/articles/<uuid:article_id>/revisions/", AdminArticleRevisionsView.as_view(), name="admin-article-revisions"),

    # Admin Live Internet Data Puller
    path("admin/ingest/sources/", AdminLiveSourcesView.as_view(), name="admin-ingest-sources"),
    path("admin/ingest/pull/", AdminPullLiveDataView.as_view(), name="admin-ingest-pull"),

    # Admin AI Editorial Studio
    path("admin/ai/topics/", AdminAITopicsView.as_view(), name="admin-ai-topics"),
    path("admin/ai/research/", AdminAIResearchView.as_view(), name="admin-ai-research"),
    path("admin/ai/generate-article/", AdminAIGenerateArticleView.as_view(), name="admin-ai-generate-article"),
    path("admin/ai/social-content/", AdminAISocialContentView.as_view(), name="admin-ai-social-content"),
    path("admin/ai/providers/", AdminAIProviderListCreateView.as_view(), name="admin-ai-providers"),
    path("admin/ai/providers/<int:pk>/", AdminAIProviderDetailView.as_view(), name="admin-ai-provider-detail"),
    path("admin/ai/usage/", AdminAIUsageView.as_view(), name="admin-ai-usage"),

    # Admin Taxonomy, Topics, Research, Schedule
    path("admin/categories/", AdminCategoryListCreateView.as_view(), name="admin-categories"),
    path("admin/categories/<int:pk>/", AdminCategoryDetailView.as_view(), name="admin-category-detail"),
    path("admin/tags/", AdminTagListCreateView.as_view(), name="admin-tags"),
    path("admin/tags/<int:pk>/", AdminTagDetailView.as_view(), name="admin-tag-detail"),
    path("admin/topics/", AdminTopicIdeaListCreateView.as_view(), name="admin-topics"),
    path("admin/topics/<uuid:pk>/", AdminTopicIdeaDetailView.as_view(), name="admin-topic-detail"),
    path("admin/research/", AdminResearchReportListCreateView.as_view(), name="admin-research"),
    path("admin/research/<uuid:pk>/", AdminResearchReportDetailView.as_view(), name="admin-research-detail"),
    path("admin/schedule/", AdminPublishingScheduleListView.as_view(), name="admin-schedule"),

    # Admin Users, Comments, Media, Newsletter, Monetisation
    path("admin/users/", AdminUserListView.as_view(), name="admin-users"),
    path("admin/users/<uuid:user_id>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("admin/roles/", AdminRoleListView.as_view(), name="admin-roles"),
    path("admin/comments/", AdminCommentListView.as_view(), name="admin-comments"),
    path("admin/comments/<uuid:comment_id>/", AdminCommentDetailView.as_view(), name="admin-comment-detail"),
    path("admin/media/", AdminMediaListCreateView.as_view(), name="admin-media"),
    path("admin/media/<uuid:pk>/", AdminMediaDetailView.as_view(), name="admin-media-detail"),
    path("admin/newsletter/subscribers/", AdminNewsletterSubscriberListView.as_view(), name="admin-newsletter-subscribers"),
    path("admin/newsletter/campaigns/", AdminNewsletterCampaignListCreateView.as_view(), name="admin-newsletter-campaigns"),
    path("admin/ads/", AdminAdvertisementListCreateView.as_view(), name="admin-ads"),
    path("admin/ads/<uuid:pk>/", AdminAdvertisementDetailView.as_view(), name="admin-ad-detail"),
    path("admin/sponsored/", AdminSponsoredListCreateView.as_view(), name="admin-sponsored"),
    path("admin/sponsored/<uuid:pk>/", AdminSponsoredDetailView.as_view(), name="admin-sponsored-detail"),
    path("admin/affiliates/", AdminAffiliateListCreateView.as_view(), name="admin-affiliates"),
    path("admin/affiliates/<uuid:pk>/", AdminAffiliateDetailView.as_view(), name="admin-affiliate-detail"),
]

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/v1/", include(api_v1_patterns)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
