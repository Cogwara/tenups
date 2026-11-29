import os
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole, IsEditorialStaff
from apps.ai_engine.models import AIProvider, AIUsageLog
from apps.ai_engine.services import (
    discover_topics,
    generate_article_draft,
    generate_research_brief,
    generate_social_media_pack,
)
from apps.content.models import Article
from apps.content.serializers import ArticleDetailSerializer, ResearchReportSerializer


class AIProviderSerializer(serializers.ModelSerializer):
    api_key_configured = serializers.SerializerMethodField()

    class Meta:
        model = AIProvider
        fields = [
            "id",
            "slug",
            "name",
            "role_description",
            "model_name",
            "base_url",
            "api_key_env_var",
            "api_key_configured",
            "is_active",
            "is_default",
            "priority",
            "max_tokens",
            "temperature",
            "rate_limit_per_minute",
            "monthly_token_budget",
            "notes",
        ]

    def get_api_key_configured(self, obj):
        if obj.slug == AIProvider.PROVIDER_OLLAMA:
            return bool(obj.base_url)
        if not obj.api_key_env_var:
            return False
        return bool(os.getenv(obj.api_key_env_var, "").strip())


class AIUsageLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True, default="")

    class Meta:
        model = AIUsageLog
        fields = [
            "id",
            "provider_slug",
            "user_email",
            "task_type",
            "model_name",
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
            "latency_ms",
            "status",
            "error_message",
            "created_at",
        ]


class AdminAIProviderListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = AIProviderSerializer
    queryset = AIProvider.objects.all()
    pagination_class = None


class AdminAIProviderDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AIProviderSerializer
    queryset = AIProvider.objects.all()

    def perform_update(self, serializer):
        instance = serializer.save()
        if instance.is_default:
            AIProvider.objects.exclude(pk=instance.pk).update(is_default=False)


class AdminAITopicsView(APIView):
    permission_classes = [IsEditorialStaff]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        result = discover_topics(
            category_slug=request.data.get("category_slug", ""),
            region_focus=request.data.get("region_focus", "global"),
            topic_type=request.data.get("topic_type", "trending"),
            count=int(request.data.get("count", 10)),
            save_ideas=bool(request.data.get("save_ideas", False)),
            preferred_provider=request.data.get("provider", ""),
            user=request.user,
        )
        return Response(result, status=status.HTTP_200_OK)


class AdminAIResearchView(APIView):
    permission_classes = [IsEditorialStaff]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        topic = (request.data.get("topic") or "").strip()
        if not topic:
            return Response({"topic": ["A topic is required to generate a research brief."]}, status=status.HTTP_400_BAD_REQUEST)
        report, resp = generate_research_brief(
            topic=topic,
            category_slug=request.data.get("category_slug", ""),
            ranking_criteria=request.data.get("ranking_criteria", ""),
            preferred_provider=request.data.get("provider", ""),
            user=request.user,
        )
        return Response(
            {
                "provider_used": resp.provider_slug,
                "model_used": resp.model_name,
                "used_template_fallback": resp.used_template_fallback,
                "research_report": ResearchReportSerializer(report).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminAIGenerateArticleView(APIView):
    permission_classes = [IsEditorialStaff]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        topic = (request.data.get("topic") or "").strip()
        category_slug = (request.data.get("category_slug") or "world").strip()
        if not topic:
            return Response({"topic": ["Topic is required to generate a draft article."]}, status=status.HTTP_400_BAD_REQUEST)

        article, resp = generate_article_draft(
            topic=topic,
            category_slug=category_slug,
            article_type=request.data.get("article_type", Article.TYPE_TOP_10),
            ranking_criteria=request.data.get("ranking_criteria", ""),
            research_report_id=request.data.get("research_report_id"),
            preferred_provider=request.data.get("provider", ""),
            user=request.user,
        )
        return Response(
            {
                "provider_used": resp.provider_slug,
                "model_used": resp.model_name,
                "used_template_fallback": resp.used_template_fallback,
                "editorial_notice": "Saved as AI Generated draft. Human review and Editor approval are required before publishing.",
                "article": ArticleDetailSerializer(article, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminAISocialContentView(APIView):
    permission_classes = [IsEditorialStaff]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        article = None
        article_id = request.data.get("article_id")
        if article_id:
            article = get_object_or_404(Article, id=article_id)
        title = request.data.get("title", "").strip()
        if not article and not title:
            return Response({"title": ["Provide either article_id or title."]}, status=status.HTTP_400_BAD_REQUEST)

        pack, resp = generate_social_media_pack(
            article=article,
            title=title,
            summary=request.data.get("summary", ""),
            video_duration=request.data.get("video_duration", "60 seconds"),
            preferred_provider=request.data.get("provider", ""),
            user=request.user,
        )
        return Response(
            {
                "provider_used": resp.provider_slug,
                "model_used": resp.model_name,
                "used_template_fallback": resp.used_template_fallback,
                "social_content": pack,
            }
        )


class AdminAIUsageView(APIView):
    permission_classes = [IsEditorialStaff]

    def get(self, request):
        by_provider = list(
            AIUsageLog.objects.values("provider_slug")
            .annotate(requests=Count("id"), tokens=Sum("total_tokens"))
            .order_by("-requests")
        )
        by_task = list(
            AIUsageLog.objects.values("task_type")
            .annotate(requests=Count("id"), tokens=Sum("total_tokens"))
            .order_by("-requests")
        )
        recent = AIUsageLogSerializer(AIUsageLog.objects.select_related("user")[:25], many=True).data
        totals = AIUsageLog.objects.aggregate(
            total_requests=Count("id"),
            total_tokens=Sum("total_tokens"),
        )
        return Response(
            {
                "totals": {
                    "total_requests": totals["total_requests"] or 0,
                    "total_tokens": totals["total_tokens"] or 0,
                },
                "by_provider": by_provider,
                "by_task": by_task,
                "recent_logs": recent,
            }
        )
