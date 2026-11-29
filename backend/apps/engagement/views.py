import hashlib
from django.db import IntegrityError, transaction
from django.db.models import Count, F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEditorialStaff
from apps.accounts.serializers import ProfileUpdateSerializer, UserSerializer
from apps.accounts.services import update_user_profile
from apps.analytics.services import get_client_ip, log_audit
from apps.content.models import Article, RankingItem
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
from apps.engagement.serializers import (
    CommentCreateSerializer,
    CommentSerializer,
    NewsletterCampaignSerializer,
    NewsletterSubscribeSerializer,
    NewsletterSubscriberSerializer,
    NotificationSerializer,
    ReaderVoteCreateSerializer,
    ReadingHistorySerializer,
    SavedArticleSerializer,
)


def _voter_fingerprint(request) -> str:
    if request.user.is_authenticated:
        return f"user:{request.user.id}"
    ip = get_client_ip(request) or "unknown"
    ua = request.META.get("HTTP_USER_AGENT", "")[:120]
    raw = f"{ip}|{ua}"
    return "anon:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:48]


class ArticleLikeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, article_id):
        article = get_object_or_404(Article, id=article_id, status=Article.STATUS_PUBLISHED)
        existing = ArticleLike.objects.filter(article=article, user=request.user).first()
        if existing:
            existing.delete()
            Article.objects.filter(pk=article.pk, likes__gt=0).update(likes=F("likes") - 1)
            liked = False
        else:
            ArticleLike.objects.create(article=article, user=request.user)
            Article.objects.filter(pk=article.pk).update(likes=F("likes") + 1)
            liked = True
        article.refresh_from_db(fields=["likes"])
        return Response({"liked": liked, "likes": article.likes})


class ArticleShareView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, article_id):
        article = get_object_or_404(Article, id=article_id, status=Article.STATUS_PUBLISHED)
        platform = request.data.get("platform", "copy")
        valid_platforms = {c[0] for c in ArticleShare.PLATFORM_CHOICES}
        if platform not in valid_platforms:
            platform = "copy"
        ip = get_client_ip(request) or ""
        ArticleShare.objects.create(
            article=article,
            user=request.user if request.user.is_authenticated else None,
            platform=platform,
            ip_hash=hashlib.sha256(ip.encode("utf-8")).hexdigest() if ip else "",
        )
        Article.objects.filter(pk=article.pk).update(shares=F("shares") + 1)
        article.refresh_from_db(fields=["shares"])
        return Response({"platform": platform, "shares": article.shares}, status=status.HTTP_201_CREATED)


class ArticleCommentsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, article_id):
        article = get_object_or_404(Article, id=article_id)
        comments = Comment.objects.filter(
            article=article, status="published", is_correction_feedback=False
        ).select_related("user", "user__profile")
        return Response(CommentSerializer(comments, many=True).data)

    def post(self, request, article_id):
        article = get_object_or_404(Article, id=article_id, status=Article.STATUS_PUBLISHED)
        if not article.allow_comments:
            return Response({"detail": "Comments are disabled for this article."}, status=status.HTTP_403_FORBIDDEN)
        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if not request.user.is_authenticated and not data.get("guest_name"):
            return Response(
                {"guest_name": ["Please sign in or provide your name to comment."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        parent = None
        if data.get("parent_id"):
            parent = Comment.objects.filter(id=data["parent_id"], article=article).first()

        comment = Comment.objects.create(
            article=article,
            user=request.user if request.user.is_authenticated else None,
            guest_name=data.get("guest_name", ""),
            guest_email=data.get("guest_email", ""),
            parent=parent,
            body=data["body"],
            is_correction_feedback=data.get("is_correction_feedback", False),
            status="pending" if data.get("is_correction_feedback") else "published",
        )
        if article.author and (not request.user.is_authenticated or article.author != request.user):
            Notification.objects.create(
                user=article.author,
                event_type="comment_received",
                title=f"New {'correction feedback' if comment.is_correction_feedback else 'comment'} on {article.title[:90]}",
                message=comment.body[:200],
                link_url=f"/article/{article.slug}",
            )
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


# ==================== READER ACCOUNT & VOTING ====================


class ReaderProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = update_user_profile(request.user, serializer.validated_data)
        return Response(UserSerializer(user).data)


class ReaderSavedListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        saved = SavedArticle.objects.filter(user=request.user).select_related(
            "article", "article__category", "article__author", "article__author__profile"
        ).prefetch_related("article__tags")
        return Response(SavedArticleSerializer(saved, many=True).data)

    def post(self, request):
        article_id = request.data.get("article_id")
        article = get_object_or_404(Article, id=article_id, status=Article.STATUS_PUBLISHED)
        saved, created = SavedArticle.objects.get_or_create(
            user=request.user,
            article=article,
            defaults={"notes": request.data.get("notes", "")},
        )
        return Response(
            SavedArticleSerializer(saved).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ReaderSavedDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, saved_id):
        # Accept either SavedArticle.id OR Article.id for mobile/web ergonomics
        deleted, _ = SavedArticle.objects.filter(user=request.user, id=saved_id).delete()
        if not deleted:
            deleted, _ = SavedArticle.objects.filter(user=request.user, article_id=saved_id).delete()
        if not deleted:
            return Response({"detail": "Saved article not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReaderHistoryView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ReadingHistorySerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False) or not self.request.user.is_authenticated:
            return ReadingHistory.objects.none()
        return (
            ReadingHistory.objects.filter(user=self.request.user)
            .select_related("article", "article__category", "article__author", "article__author__profile")
            .prefetch_related("article__tags")
            .order_by("-last_read_at")
        )


class ReaderNotificationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifs = Notification.objects.filter(user=request.user)[:30]
        return Response(NotificationSerializer(notifs, many=True).data)

    def post(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({"detail": "Notifications marked as read."})


class ReaderVoteView(APIView):
    """
    Reader Poll Voting (strictly separated from TENUPS Editorial Rankings).
    Prevents duplicate votes per article using user ID or anonymized fingerprint.
    """

    permission_classes = [AllowAny]

    def get(self, request, article_id=None):
        aid = article_id or request.query_params.get("article_id")
        article = get_object_or_404(Article, id=aid)
        counts = (
            ReaderVote.objects.filter(article=article)
            .values("ranking_item_id", "ranking_item__number", "ranking_item__title")
            .annotate(votes=Count("id"))
            .order_by("-votes")
        )
        total = ReaderVote.objects.filter(article=article).count()
        return Response(
            {
                "article_id": str(article.id),
                "label": "Reader-Voted Poll Results (Independent of TENUPS Editorial Ranking)",
                "voting_enabled": article.allow_reader_voting,
                "total_votes": total,
                "results": list(counts),
            }
        )

    def post(self, request):
        serializer = ReaderVoteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        article = get_object_or_404(
            Article, id=serializer.validated_data["article_id"], status=Article.STATUS_PUBLISHED
        )
        if not article.allow_reader_voting:
            return Response(
                {"detail": "Reader voting is disabled for this article."},
                status=status.HTTP_403_FORBIDDEN,
            )
        item = get_object_or_404(
            RankingItem, id=serializer.validated_data["ranking_item_id"], article=article
        )
        fp = _voter_fingerprint(request)
        try:
            with transaction.atomic():
                vote = ReaderVote.objects.create(
                    article=article,
                    ranking_item=item,
                    user=request.user if request.user.is_authenticated else None,
                    voter_fingerprint=fp,
                )
        except IntegrityError:
            return Response(
                {"detail": "You have already voted in this article's reader poll."},
                status=status.HTTP_409_CONFLICT,
            )

        total = ReaderVote.objects.filter(article=article).count()
        item_votes = ReaderVote.objects.filter(ranking_item=item).count()
        return Response(
            {
                "id": str(vote.id),
                "article_id": str(article.id),
                "ranking_item_id": str(item.id),
                "item_votes": item_votes,
                "total_votes": total,
                "voted_at": vote.created_at,
                "notice": "Recorded in Reader Poll (separate from TENUPS editorial ranking).",
            },
            status=status.HTTP_201_CREATED,
        )


# ==================== NEWSLETTER ====================


class NewsletterSubscribeView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = NewsletterSubscribeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        sub, created = NewsletterSubscriber.objects.update_or_create(
            email=email,
            defaults={
                "name": serializer.validated_data.get("name", ""),
                "source": serializer.validated_data.get("source", "website"),
                "is_active": True,
                "unsubscribed_at": None,
            },
        )
        return Response(
            {
                "detail": "Subscribed to TENUPS newsletter.",
                "subscriber": NewsletterSubscriberSerializer(sub).data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class NewsletterUnsubscribeView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").lower().strip()
        token = request.data.get("token")
        qs = NewsletterSubscriber.objects.all()
        if token:
            sub = qs.filter(unsubscribe_token=token).first()
        elif email:
            sub = qs.filter(email=email).first()
        else:
            return Response({"detail": "Provide an email or unsubscribe token."}, status=status.HTTP_400_BAD_REQUEST)
        if not sub:
            return Response({"detail": "Subscription not found."}, status=status.HTTP_404_NOT_FOUND)
        sub.is_active = False
        sub.unsubscribed_at = timezone.now()
        sub.save(update_fields=["is_active", "unsubscribed_at", "updated_at"])
        return Response({"detail": "Successfully unsubscribed."})


# ==================== ADMIN MODERATION & NEWSLETTER ====================


class AdminCommentListView(generics.ListAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = CommentSerializer

    def get_queryset(self):
        qs = Comment.objects.select_related("article", "user", "user__profile").order_by("-created_at")
        st = self.request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        return qs


class AdminCommentDetailView(APIView):
    permission_classes = [IsEditorialStaff]

    def patch(self, request, comment_id):
        comment = get_object_or_404(Comment, id=comment_id)
        new_status = request.data.get("status")
        if new_status not in dict(Comment.STATUS_CHOICES):
            return Response({"status": ["Invalid status."]}, status=status.HTTP_400_BAD_REQUEST)
        comment.status = new_status
        comment.save(update_fields=["status", "updated_at"])
        log_audit(request.user, "comment_moderate", "Comment", str(comment.id), f"Set comment status to {new_status}", request=request)
        return Response(CommentSerializer(comment).data)

    def delete(self, request, comment_id):
        comment = get_object_or_404(Comment, id=comment_id)
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminNewsletterSubscriberListView(generics.ListAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = NewsletterSubscriberSerializer
    queryset = NewsletterSubscriber.objects.all()


class AdminNewsletterCampaignListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = NewsletterCampaignSerializer
    queryset = NewsletterCampaign.objects.all()

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            recipient_count=NewsletterSubscriber.objects.filter(is_active=True).count(),
        )
