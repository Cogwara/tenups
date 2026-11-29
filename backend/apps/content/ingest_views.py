from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEditorialStaff
from apps.content.ingestion import list_live_sources, pull_live_top10s
from apps.content.serializers import ArticleListSerializer


class AdminLiveSourcesView(APIView):
    permission_classes = [IsEditorialStaff]

    def get(self, request):
        return Response({"sources": list_live_sources()})


class AdminPullLiveDataView(APIView):
    permission_classes = [IsEditorialStaff]

    def post(self, request):
        source_keys = request.data.get("source_keys")
        custom_rss_url = (request.data.get("custom_rss_url") or "").strip()
        wikipedia_query = (request.data.get("wikipedia_query") or "").strip()
        custom_title = (request.data.get("custom_title") or "").strip()
        category_slug = (request.data.get("category_slug") or "world").strip()
        publish_immediately = bool(request.data.get("publish_immediately", True))
        set_featured = bool(request.data.get("set_featured", True))

        if isinstance(source_keys, str):
            source_keys = [source_keys]

        result = pull_live_top10s(
            source_keys=source_keys,
            custom_rss_url=custom_rss_url,
            wikipedia_query=wikipedia_query,
            custom_title=custom_title,
            category_slug=category_slug,
            publish_immediately=publish_immediately,
            set_featured=set_featured,
            user=request.user,
            request=request,
        )

        articles = result["articles"]
        errors = result["errors"]
        if not articles and errors:
            return Response(
                {
                    "detail": errors[0]["error"],
                    "pulled_count": 0,
                    "articles": [],
                    "errors": errors,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "pulled_count": len(articles),
                "published_to_front_page": bool(publish_immediately and request.user.can_publish()),
                "articles": ArticleListSerializer(articles, many=True).data,
                "errors": errors,
            },
            status=status.HTTP_201_CREATED,
        )
