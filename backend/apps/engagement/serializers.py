from rest_framework import serializers

from apps.content.serializers import ArticleListSerializer
from apps.engagement.models import (
    Comment,
    NewsletterCampaign,
    NewsletterSubscriber,
    Notification,
    ReaderVote,
    ReadingHistory,
    SavedArticle,
)


class CommentSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()
    author_avatar = serializers.SerializerMethodField()
    article_title = serializers.CharField(source="article.title", read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "article",
            "article_title",
            "parent",
            "author_name",
            "author_avatar",
            "body",
            "status",
            "is_correction_feedback",
            "likes_count",
            "created_at",
        ]
        read_only_fields = ["id", "article", "status", "likes_count", "created_at"]

    def get_author_name(self, obj):
        if obj.user:
            return obj.user.full_name
        return obj.guest_name or "TENUPS Reader"

    def get_author_avatar(self, obj):
        if obj.user and hasattr(obj.user, "profile"):
            return obj.user.profile.avatar_url
        return ""


class CommentCreateSerializer(serializers.Serializer):
    body = serializers.CharField(min_length=2, max_length=2000)
    parent_id = serializers.UUIDField(required=False, allow_null=True)
    guest_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    guest_email = serializers.EmailField(required=False, allow_blank=True, default="")
    is_correction_feedback = serializers.BooleanField(required=False, default=False)


class SavedArticleSerializer(serializers.ModelSerializer):
    article = ArticleListSerializer(read_only=True)
    article_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = SavedArticle
        fields = ["id", "article", "article_id", "notes", "created_at"]


class ReadingHistorySerializer(serializers.ModelSerializer):
    article = ArticleListSerializer(read_only=True)

    class Meta:
        model = ReadingHistory
        fields = ["id", "article", "progress_percent", "read_count", "last_read_at"]


class ReaderVoteCreateSerializer(serializers.Serializer):
    article_id = serializers.UUIDField()
    ranking_item_id = serializers.UUIDField()


class ReaderVoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReaderVote
        fields = ["id", "article", "ranking_item", "created_at"]


class NewsletterSubscribeSerializer(serializers.Serializer):
    email = serializers.EmailField()
    name = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    source = serializers.CharField(max_length=60, required=False, allow_blank=True, default="website")


class NewsletterSubscriberSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = ["id", "email", "name", "is_active", "is_verified", "source", "subscribed_at", "unsubscribed_at"]


class NewsletterCampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterCampaign
        fields = [
            "id",
            "title",
            "subject",
            "preview_text",
            "body_html",
            "body_text",
            "status",
            "scheduled_for",
            "sent_at",
            "recipient_count",
            "is_sponsored",
            "sponsor_name",
            "sponsor_url",
            "created_at",
        ]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "event_type", "channel", "title", "message", "link_url", "is_read", "created_at"]
