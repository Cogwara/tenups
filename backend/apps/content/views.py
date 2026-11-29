from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime
from rest_framework import generics, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from apps.accounts.models import Role, User
from apps.accounts.permissions import CanPublishContent, IsAdminRole, IsEditorialStaff
from apps.accounts.serializers import AuthorPublicSerializer
from apps.analytics.services import log_audit
from apps.content.item_enrichment import get_item_enrichment
from apps.content.models import (
    Article,
    ArticleRevision,
    Category,
    PublishingSchedule,
    RankingItem,
    ResearchReport,
    Tag,
    TopicIdea,
)
from apps.content.serializers import (
    ArticleDetailSerializer,
    ArticleListSerializer,
    ArticleRevisionSerializer,
    ArticleWriteSerializer,
    CategorySerializer,
    PublishingScheduleSerializer,
    RankingItemSerializer,
    ReaderTopicSuggestionSerializer,
    ResearchReportSerializer,
    TagSerializer,
    TopicIdeaSerializer,
)
from apps.content.services import (
    approve_article,
    create_or_update_article,
    duplicate_article,
    perform_global_search,
    publish_article,
    schedule_article,
)
from apps.engagement.models import ReadingHistory


def _published_articles_qs():
    return (
        Article.objects.filter(status=Article.STATUS_PUBLISHED)
        .select_related("category", "subcategory", "author", "author__profile")
        .prefetch_related("tags", "ranking_items", "sections", "sources")
        .annotate(ranking_items_count=Count("ranking_items", distinct=True))
    )


# ==================== PUBLIC ARTICLE ENDPOINTS ====================


class ArticleListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer
    filterset_fields = ["article_type", "is_featured", "is_editors_pick", "is_trending"]
    search_fields = ["title", "subtitle", "introduction", "tags__name"]
    ordering_fields = ["published_at", "views", "likes", "shares", "reading_time"]
    ordering = ["-published_at"]

    def get_queryset(self):
        qs = _published_articles_qs()
        category = self.request.query_params.get("category")
        tag = self.request.query_params.get("tag")
        author = self.request.query_params.get("author")
        if category:
            qs = qs.filter(category__slug=category)
        if tag:
            qs = qs.filter(tags__slug=tag)
        if author:
            qs = qs.filter(author__username=author)
        return qs.distinct()


class OptionalJWTAuthentication(JWTAuthentication):
    """
    Authenticate valid JWTs on public endpoints (so likes/saved/history work),
    but treat expired or invalid tokens as anonymous instead of returning 401.
    """

    def authenticate(self, request):
        try:
            return super().authenticate(request)
        except (AuthenticationFailed, InvalidToken, TokenError):
            return None


class ArticleDetailView(APIView):
    authentication_classes = [OptionalJWTAuthentication]
    permission_classes = [AllowAny]

    def get(self, request, slug):
        qs = _published_articles_qs()
        if request.user.is_authenticated and request.user.has_editorial_access():
            qs = (
                Article.objects.select_related("category", "subcategory", "author", "author__profile")
                .prefetch_related("tags", "ranking_items", "sections", "sources")
            )
        article = get_object_or_404(qs, slug=slug)
        # Increment views atomically
        Article.objects.filter(pk=article.pk).update(views=F("views") + 1)
        article.refresh_from_db(fields=["views"])

        # Track reading history for authenticated readers (web + mobile)
        if request.user.is_authenticated:
            hist, created = ReadingHistory.objects.get_or_create(
                user=request.user,
                article=article,
                defaults={"progress_percent": 25},
            )
            if not created:
                ReadingHistory.objects.filter(pk=hist.pk).update(read_count=F("read_count") + 1)

        serializer = ArticleDetailSerializer(article, context={"request": request})
        return Response(serializer.data)


class RankingItemDetailView(APIView):
    """
    Deep-dive detail endpoint for an individual ranked entry (#1..#10) inside a Top 10 article.
    Returns full item metadata, live background enrichment, parent article context,
    prev/next rank navigation, reader poll share, and related sources.
    """

    authentication_classes = [OptionalJWTAuthentication]
    permission_classes = [AllowAny]

    def get(self, request, slug, number):
        qs = _published_articles_qs()
        if request.user.is_authenticated and request.user.has_editorial_access():
            qs = (
                Article.objects.select_related("category", "subcategory", "author", "author__profile")
                .prefetch_related("tags", "ranking_items", "sections", "sources")
            )
        article = get_object_or_404(qs, slug=slug)
        items_asc = list(article.ranking_items.all().order_by("number"))
        target = next((it for it in items_asc if it.number == number), None)
        if target is None:
            return Response(
                {"detail": f"Rank #{number} was not found in this Top 10 article."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Navigation helpers: prev_rank = better/higher rank (e.g. #1 from #2), next_rank = lower rank (#3 from #2)
        idx = items_asc.index(target)
        higher_rank = items_asc[idx - 1] if idx > 0 else None
        lower_rank = items_asc[idx + 1] if idx < len(items_asc) - 1 else None
        leader = items_asc[0] if items_asc else None

        # Reader vote stats for this article
        total_votes = 0
        item_votes = 0
        user_voted_item_id = None
        for it in items_asc:
            cnt = it.reader_votes.count()
            total_votes += cnt
            if it.id == target.id:
                item_votes = cnt
        if request.user.is_authenticated:
            existing_vote = article.reader_votes.filter(user=request.user).first()
            if existing_vote:
                user_voted_item_id = str(existing_vote.ranking_item_id)

        vote_share = round((item_votes / total_votes) * 100, 1) if total_votes > 0 else 0.0

        # Live on-demand background enrichment (cached)
        extended_info = get_item_enrichment(target, article)

        # Item-specific sources plus top article sources
        item_sources = [
            {
                "id": str(s.id),
                "title": s.title,
                "publisher": s.publisher,
                "url": s.url,
                "notes": s.notes,
            }
            for s in article.sources.all()
            if s.ranking_item_id in (None, target.id)
        ][:6]

        def _compact_rank(it: RankingItem | None):
            if not it:
                return None
            return {
                "id": str(it.id),
                "number": it.number,
                "title": it.title,
                "subtitle": it.subtitle,
                "image": it.image,
            }

        return Response(
            {
                "item": RankingItemSerializer(target, context={"request": request}).data,
                "extended_info": extended_info,
                "article": {
                    "id": str(article.id),
                    "slug": article.slug,
                    "title": article.title,
                    "subtitle": article.subtitle,
                    "published_at": article.published_at,
                    "ranking_criteria": article.ranking_criteria,
                    "allow_reader_voting": article.allow_reader_voting,
                    "total_items": len(items_asc),
                    "category": CategorySerializer(article.category).data if article.category else None,
                    "author": AuthorPublicSerializer(article.author).data if article.author else None,
                },
                "comparison": {
                    "rank": target.number,
                    "total_items": len(items_asc),
                    "is_top_pick": target.number == 1,
                    "is_podium": target.number <= 3,
                    "leader": _compact_rank(leader),
                    "reader_votes_count": item_votes,
                    "total_article_votes": total_votes,
                    "vote_share_percent": vote_share,
                    "user_voted_item_id": user_voted_item_id,
                },
                "navigation": {
                    "higher_rank": _compact_rank(higher_rank),
                    "lower_rank": _compact_rank(lower_rank),
                    "all_ranks": [_compact_rank(it) for it in items_asc],
                },
                "sources": item_sources,
            }
        )


class TrendingArticlesView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer

    def get_queryset(self):
        return _published_articles_qs().filter(
            Q(is_trending=True) | Q(views__gte=10000)
        ).order_by("-is_trending", "-views", "-published_at")[:10]


class FeaturedArticlesView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer

    def get_queryset(self):
        qs = _published_articles_qs().filter(is_featured=True).order_by("-published_at")
        if not qs.exists():
            return _published_articles_qs().order_by("-views")[:5]
        return qs[:6]


class PopularArticlesView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer

    def get_queryset(self):
        return _published_articles_qs().order_by("-views", "-likes")[:10]


class LatestArticlesView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer

    def get_queryset(self):
        return _published_articles_qs().order_by("-published_at")[:12]


class RelatedArticlesView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer
    pagination_class = None

    def get_queryset(self):
        article = get_object_or_404(Article, slug=self.kwargs["slug"])
        tag_ids = list(article.tags.values_list("id", flat=True))
        return (
            _published_articles_qs()
            .exclude(id=article.id)
            .filter(Q(category=article.category) | Q(tags__id__in=tag_ids))
            .distinct()
            .order_by("-views", "-published_at")[:6]
        )


# ==================== CATEGORIES, TAGS & SEARCH ====================


class CategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return (
            Category.objects.prefetch_related("subcategories")
            .annotate(
                articles_count=Count(
                    "articles", filter=Q(articles__status=Article.STATUS_PUBLISHED), distinct=True
                )
            )
            .order_by("display_order", "name")
        )


class CategoryDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Category.objects.prefetch_related("subcategories").annotate(
            articles_count=Count(
                "articles", filter=Q(articles__status=Article.STATUS_PUBLISHED), distinct=True
            )
        )


class CategoryArticlesView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ArticleListSerializer

    def get_queryset(self):
        slug = self.kwargs["slug"]
        get_object_or_404(Category, slug=slug)
        qs = _published_articles_qs().filter(category__slug=slug)
        sort = self.request.query_params.get("sort", "latest")
        article_type = self.request.query_params.get("article_type")
        if article_type:
            qs = qs.filter(article_type=article_type)
        if sort == "trending":
            return qs.order_by("-is_trending", "-views", "-published_at")
        if sort == "popular":
            return qs.order_by("-views", "-likes")
        return qs.order_by("-published_at")


class TagListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TagSerializer
    pagination_class = None

    def get_queryset(self):
        return Tag.objects.annotate(
            articles_count=Count(
                "articles", filter=Q(articles__status=Article.STATUS_PUBLISHED), distinct=True
            )
        ).order_by("-articles_count", "name")


class GlobalSearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        category_slug = request.query_params.get("category", "").strip()
        article_type = request.query_params.get("article_type", "").strip()
        date_from = request.query_params.get("date_from", "").strip()

        results = perform_global_search(
            query=q,
            category_slug=category_slug,
            article_type=article_type,
            date_from=date_from,
            user=request.user,
        )

        authors_qs = (
            User.objects.select_related("profile")
            .filter(
                role__slug__in=[Role.EDITOR, Role.AUTHOR, Role.ADMIN, Role.SUPER_ADMIN],
                is_active=True,
            )
            .filter(
                Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(username__icontains=q)
            )[:5]
            if q
            else User.objects.none()
        )

        return Response(
            {
                "query": q,
                "total_articles": results["articles_qs"].count(),
                "articles": ArticleListSerializer(results["articles_qs"][:24], many=True).data,
                "categories": CategorySerializer(results["categories_qs"], many=True).data,
                "tags": TagSerializer(results["tags_qs"], many=True).data,
                "authors": AuthorPublicSerializer(authors_qs, many=True).data,
                "autocomplete": results["autocomplete"],
                "trending_searches": results["trending_searches"],
            }
        )


class ReaderTopicSuggestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ReaderTopicSuggestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        category = None
        if data.get("category_slug"):
            category = Category.objects.filter(slug=data["category_slug"]).first()

        idea = TopicIdea.objects.create(
            topic=data["topic"],
            category=category,
            description=data.get("description", ""),
            region_focus=data.get("region_focus", "global"),
            suggester_name=data.get("suggester_name", ""),
            suggester_email=data.get("suggester_email", ""),
            suggested_by=request.user if request.user.is_authenticated else None,
            is_reader_suggestion=True,
            status="new",
        )
        return Response(TopicIdeaSerializer(idea).data, status=status.HTTP_201_CREATED)


# ==================== ADMIN CONTENT MANAGEMENT ENDPOINTS ====================


class AdminArticleListCreateView(APIView):
    permission_classes = [IsEditorialStaff]

    def get(self, request):
        qs = (
            Article.objects.select_related("category", "author", "author__profile")
            .prefetch_related("tags")
            .annotate(ranking_items_count=Count("ranking_items", distinct=True))
            .order_by("-updated_at")
        )
        st = request.query_params.get("status")
        cat = request.query_params.get("category")
        q = request.query_params.get("q")
        if st:
            qs = qs.filter(status=st)
        if cat:
            qs = qs.filter(category__slug=cat)
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(subtitle__icontains=q))
        serializer = ArticleListSerializer(qs[:100], many=True)
        return Response({"count": qs.count(), "results": serializer.data})

    def post(self, request):
        serializer = ArticleWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        article = create_or_update_article(serializer.validated_data, request.user, request=request)
        return Response(
            ArticleDetailSerializer(article, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class AdminArticleDetailView(APIView):
    permission_classes = [IsEditorialStaff]

    def get(self, request, article_id):
        article = get_object_or_404(
            Article.objects.select_related("category", "author", "author__profile").prefetch_related(
                "tags", "ranking_items", "sections", "sources"
            ),
            id=article_id,
        )
        return Response(ArticleDetailSerializer(article, context={"request": request}).data)

    def put(self, request, article_id):
        article = get_object_or_404(Article, id=article_id)
        serializer = ArticleWriteSerializer(instance=article, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = create_or_update_article(
            serializer.validated_data, request.user, instance=article, request=request
        )
        return Response(ArticleDetailSerializer(updated, context={"request": request}).data)

    def patch(self, request, article_id):
        return self.put(request, article_id)

    def delete(self, request, article_id):
        if not request.user.can_publish():
            return Response(
                {"detail": "Only Editors or Administrators can delete articles."},
                status=status.HTTP_403_FORBIDDEN,
            )
        article = get_object_or_404(Article, id=article_id)
        title = article.title
        article.delete()
        log_audit(request.user, "article_delete", "Article", str(article_id), f"Deleted {title}", request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminArticleApproveView(APIView):
    permission_classes = [CanPublishContent]

    def post(self, request, article_id):
        article = get_object_or_404(Article, id=article_id)
        updated = approve_article(article, request.user, request=request)
        return Response(ArticleDetailSerializer(updated, context={"request": request}).data)


class AdminArticlePublishView(APIView):
    permission_classes = [CanPublishContent]

    def post(self, request, article_id):
        article = get_object_or_404(Article, id=article_id)
        updated = publish_article(article, request.user, request=request)
        return Response(ArticleDetailSerializer(updated, context={"request": request}).data)


class AdminArticleScheduleView(APIView):
    permission_classes = [CanPublishContent]

    def post(self, request, article_id):
        article = get_object_or_404(Article, id=article_id)
        raw_dt = request.data.get("scheduled_for")
        scheduled_for = parse_datetime(raw_dt) if isinstance(raw_dt, str) else None
        if not scheduled_for:
            return Response(
                {"scheduled_for": ["Provide a valid ISO-8601 future datetime."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        sched = schedule_article(
            article, request.user, scheduled_for, notes=request.data.get("notes", ""), request=request
        )
        return Response(PublishingScheduleSerializer(sched).data, status=status.HTTP_200_OK)


class AdminArticleDuplicateView(APIView):
    permission_classes = [IsEditorialStaff]

    def post(self, request, article_id):
        article = get_object_or_404(Article, id=article_id)
        copy = duplicate_article(article, request.user, request=request)
        return Response(
            ArticleDetailSerializer(copy, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class AdminArticleRevisionsView(generics.ListAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = ArticleRevisionSerializer
    pagination_class = None

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ArticleRevision.objects.none()
        return ArticleRevision.objects.filter(article_id=self.kwargs["article_id"]).select_related("edited_by")


class AdminCategoryListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return Category.objects.prefetch_related("subcategories").annotate(
            articles_count=Count("articles", distinct=True)
        )


class AdminCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = CategorySerializer
    queryset = Category.objects.all()


class AdminTagListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = TagSerializer
    pagination_class = None
    queryset = Tag.objects.annotate(articles_count=Count("articles", distinct=True))


class AdminTagDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = TagSerializer
    queryset = Tag.objects.all()


class AdminTopicIdeaListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = TopicIdeaSerializer
    queryset = TopicIdea.objects.select_related("category").all()


class AdminTopicIdeaDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = TopicIdeaSerializer
    queryset = TopicIdea.objects.all()


class AdminResearchReportListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = ResearchReportSerializer
    queryset = ResearchReport.objects.select_related("category", "topic_idea").all()


class AdminResearchReportDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = ResearchReportSerializer
    queryset = ResearchReport.objects.all()


class AdminPublishingScheduleListView(generics.ListAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = PublishingScheduleSerializer
    queryset = PublishingSchedule.objects.select_related("article", "article__category").all()
