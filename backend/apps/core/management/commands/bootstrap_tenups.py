"""
Initialize TENUPS with ONLY essential system records (NO demo articles, comments,
subscribers, media, ads, or fake analytics):
- 6 RBAC Roles
- 10 Core Content Categories
- 3 AI Provider definitions (Gemini, Groq, Ollama)
- 1 Super Admin account (admin@tenups.com) so administrators can sign in.

Usage:
    python manage.py bootstrap_tenups
    python manage.py bootstrap_tenups --purge-demo
"""

from django.core.management.base import BaseCommand
from django.db import transaction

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

CATEGORIES_DATA = [
    ("World", "world", "Countries, cities, global rankings and international discoveries.", "globe", "#0EA5E9", 1),
    ("Africa", "africa", "African countries, people, businesses, achievements and discoveries.", "compass", "#F97316", 2),
    ("Nigeria", "nigeria", "Nigerian people, businesses, opportunities and developments.", "map-pin", "#16A34A", 3),
    ("Technology", "technology", "AI, software, gadgets, inventions and technological innovation.", "cpu", "#6366F1", 4),
    ("Business", "business", "Companies, entrepreneurs, investments, wealth and business opportunities.", "briefcase", "#0F172A", 5),
    ("Entertainment", "entertainment", "Movies, music, celebrities, television and popular culture.", "film", "#EC4899", 6),
    ("Sports", "sports", "Football, basketball, athletes, competitions and sporting records.", "trophy", "#EF4444", 7),
    ("Science", "science", "Space, research, scientific discoveries and inventions.", "atom", "#14B8A6", 8),
    ("History", "history", "Historical events, personalities, civilizations and discoveries.", "landmark", "#B45309", 9),
    ("Lifestyle", "lifestyle", "Travel, food, fashion, health and lifestyle discoveries.", "sparkles", "#8B5CF6", 10),
    ("YouTube", "youtube", "Top 10 YouTube countdowns, viral videos, African creators, tech, science, and sports highlights playable right inside TENUPS.", "play-circle", "#EF4444", 11),
    ("Forbes", "forbes", "Forbes Real-Time Billionaires, Africa's richest leaders, global wealth rankings, business powerhouses, and innovation lists.", "award", "#D97706", 12),
]

ROLES_DATA = [
    (Role.SUPER_ADMIN, "Super Admin", "Unrestricted access to all platform settings, users, AI, and content.", ["*"]),
    (Role.ADMIN, "Administrator", "Manage content, users, analytics, monetisation, and AI providers.", ["manage_content", "manage_users", "manage_ai", "manage_monetisation", "publish"]),
    (Role.EDITOR, "Editor", "Review, approve, schedule, and publish editorial and AI-assisted articles.", ["review_content", "approve_content", "publish", "use_ai"]),
    (Role.AUTHOR, "Author", "Draft articles, manage research briefs, and submit for editorial review.", ["create_content", "edit_own_content", "use_ai"]),
    (Role.CONTRIBUTOR, "Contributor", "Submit draft articles and topic ideas for review.", ["create_draft", "suggest_topics"]),
    (Role.READER, "Registered Reader", "Save articles, vote in reader polls, comment, and manage reading history.", ["read", "comment", "save", "vote"]),
]


class Command(BaseCommand):
    help = "Bootstrap essential TENUPS system records without any pre-seeded demo content."

    def add_arguments(self, parser):
        parser.add_argument(
            "--purge-demo",
            action="store_true",
            help="Delete all existing articles, comments, subscribers, media, ads, logs, and non-admin demo users.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options.get("purge_demo"):
            self.stdout.write("Purging all pre-seeded demonstration content...")
            for model in [
                ReaderVote,
                ArticleShare,
                ReadingHistory,
                SavedArticle,
                ArticleLike,
                Comment,
                Notification,
                NewsletterCampaign,
                NewsletterSubscriber,
                AffiliateLink,
                SponsoredCampaign,
                Advertisement,
                PublishingSchedule,
                ArticleRevision,
                ArticleSource,
                RankingItem,
                ArticleSection,
                Article,
                ResearchReport,
                TopicIdea,
                MediaAsset,
                Tag,
                Subcategory,
                AIUsageLog,
                SearchQueryLog,
                AuditLog,
            ]:
                model.objects.all().delete()
            User.objects.exclude(email="admin@tenups.com").delete()

        # 1. Roles
        roles = {}
        for slug, name, desc, perms in ROLES_DATA:
            role, _ = Role.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "description": desc, "permissions": perms},
            )
            roles[slug] = role

        # 2. Super Admin account
        admin_user, created = User.objects.get_or_create(
            email="admin@tenups.com",
            defaults={
                "username": "tenups_admin",
                "first_name": "TENUPS",
                "last_name": "Admin",
                "role": roles[Role.SUPER_ADMIN],
                "is_staff": True,
                "is_superuser": True,
                "email_verified": True,
            },
        )
        if created:
            admin_user.set_password("TenupsDemo2026!")
            admin_user.save()
        else:
            admin_user.role = roles[Role.SUPER_ADMIN]
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save(update_fields=["role", "is_staff", "is_superuser"])
        UserProfile.objects.get_or_create(
            user=admin_user,
            defaults={"job_title": "Super Administrator"},
        )

        # 3. 10 Core Content Categories (empty, no demo cover imagery or fake counts)
        for name, slug, desc, icon, color, order in CATEGORIES_DATA:
            Category.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": desc,
                    "icon": icon,
                    "color": color,
                    "display_order": order,
                    "cover_image_url": "",
                    "meta_title": f"{name} Top 10 Lists & Rankings | TENUPS",
                    "meta_description": desc,
                },
            )

        # 4. AI Providers (keys remain in env vars)
        ai_providers = [
            ("gemini", "Google Gemini", "Primary AI content generation and research assistance", "gemini-2.0-flash", "https://generativelanguage.googleapis.com/v1beta", "GEMINI_API_KEY", True, True, 1, 15),
            ("groq", "Groq", "Fast content generation, rewriting and summarisation", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1", "GROQ_API_KEY", True, False, 2, 30),
            ("ollama", "Ollama (Local)", "Optional local open-source AI processing", "llama3.2", "http://localhost:11434", "", True, False, 3, 60),
        ]
        for slug, name, role_desc, model_name, base_url, env_var, active, default, prio, rpm in ai_providers:
            AIProvider.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "role_description": role_desc,
                    "model_name": model_name,
                    "base_url": base_url,
                    "api_key_env_var": env_var,
                    "is_active": active,
                    "is_default": default,
                    "priority": prio,
                    "rate_limit_per_minute": rpm,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"TENUPS clean bootstrap complete: {Category.objects.count()} categories, "
                f"{Article.objects.count()} articles, {User.objects.count()} user(s)."
            )
        )
