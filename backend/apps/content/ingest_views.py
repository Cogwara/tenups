import hmac
import os

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEditorialStaff
from apps.content.ingestion import (
    get_ingestion_status,
    list_live_sources,
    pull_live_top10s,
)
from apps.content.serializers import ArticleListSerializer


class AdminLiveSourcesView(APIView):
    permission_classes = [IsEditorialStaff]

    def get(self, request):
        return Response(
            {
                "status": get_ingestion_status(),
                "sources": list_live_sources(),
            }
        )


class AdminPullLiveDataView(APIView):
    permission_classes = [IsEditorialStaff]

    def post(self, request):
        source_keys = request.data.get("source_keys")
        count = int(request.data.get("count", 3))
        filter_category = (request.data.get("filter_category") or "").strip()
        custom_rss_url = (request.data.get("custom_rss_url") or "").strip()
        wikipedia_query = (request.data.get("wikipedia_query") or "").strip()
        youtube_channel_id = (request.data.get("youtube_channel_id") or "").strip()
        custom_title = (request.data.get("custom_title") or "").strip()
        category_slug = (request.data.get("category_slug") or "world").strip()
        publish_immediately = bool(request.data.get("publish_immediately", True))
        set_featured = bool(request.data.get("set_featured", True))
        update_existing = bool(request.data.get("update_existing", False))

        if isinstance(source_keys, str):
            source_keys = [source_keys]

        result = pull_live_top10s(
            source_keys=source_keys,
            count=count,
            filter_category=filter_category,
            custom_rss_url=custom_rss_url,
            wikipedia_query=wikipedia_query,
            youtube_channel_id=youtube_channel_id,
            custom_title=custom_title,
            category_slug=category_slug,
            publish_immediately=publish_immediately,
            set_featured=set_featured,
            update_existing=update_existing,
            user=request.user,
            request=request,
            audit_action="live_data_pull",
        )

        articles = result["articles"]
        errors = result["errors"]
        if not articles and errors:
            return Response(
                {
                    "detail": errors[0]["error"],
                    "pulled_count": 0,
                    "created_count": 0,
                    "updated_count": 0,
                    "articles": [],
                    "errors": errors,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "pulled_count": len(articles),
                "created_count": result.get("created_count", len(articles)),
                "updated_count": result.get("updated_count", 0),
                "published_to_front_page": bool(publish_immediately and request.user.can_publish()),
                "status": get_ingestion_status(),
                "articles": ArticleListSerializer(articles, many=True).data,
                "errors": errors,
            },
            status=status.HTTP_201_CREATED,
        )


class CronPullLiveDataView(APIView):
    """
    Automated 30-minute scheduled ingestion endpoint.
    Triggered by GitHub Actions (*/30 * * * *), Render Cron, or external scheduler.
    Protected by CRON_SECRET bearer/header token.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    def _is_authorized(self, request) -> bool:
        expected = os.getenv("CRON_SECRET", "").strip()
        if not expected:
            return False
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        bearer = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""
        header_secret = request.META.get("HTTP_X_CRON_SECRET", "").strip()
        provided = bearer or header_secret
        return bool(provided and hmac.compare_digest(provided, expected))

    def _run(self, request):
        if not self._is_authorized(request):
            return Response(
                {"detail": "Unauthorized cron trigger."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        count = int(request.query_params.get("count") or request.data.get("count") or 2)
        count = max(1, min(count, 4))
        result = pull_live_top10s(
            source_keys=["fresh"],
            count=count,
            publish_immediately=True,
            set_featured=True,
            user=None,
            request=request,
            audit_action="auto_cron_pull",
        )
        articles = result["articles"]
        return Response(
            {
                "status": "ok",
                "pulled_count": len(articles),
                "titles": [a.title for a in articles],
                "slugs": [a.slug for a in articles],
                "errors": result["errors"],
            },
            status=status.HTTP_201_CREATED if articles else status.HTTP_200_OK,
        )

    def get(self, request):
        return self._run(request)

    def post(self, request):
        return self._run(request)
