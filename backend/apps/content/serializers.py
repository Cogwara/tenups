from rest_framework import serializers

from apps.accounts.serializers import AuthorPublicSerializer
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
from apps.monetisation.models import AffiliateLink


class SubcategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Subcategory
        fields = ["id", "name", "slug", "description"]


class CategorySerializer(serializers.ModelSerializer):
    subcategories = SubcategorySerializer(many=True, read_only=True)
    articles_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "icon",
            "color",
            "cover_image_url",
            "display_order",
            "is_featured",
            "meta_title",
            "meta_description",
            "subcategories",
            "articles_count",
        ]


class TagSerializer(serializers.ModelSerializer):
    articles_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Tag
        fields = ["id", "name", "slug", "description", "articles_count"]


class ArticleSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArticleSource
        fields = [
            "id",
            "ranking_item",
            "title",
            "publisher",
            "url",
            "published_date",
            "accessed_date",
            "notes",
            "is_authoritative",
        ]


class ArticleSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArticleSection
        fields = ["id", "heading", "body", "order", "image_url", "image_alt", "image_credit"]


class RankingItemSerializer(serializers.ModelSerializer):
    reader_votes_count = serializers.SerializerMethodField()

    class Meta:
        model = RankingItem
        fields = [
            "id",
            "number",
            "title",
            "subtitle",
            "image",
            "image_alt",
            "image_credit",
            "description",
            "key_facts",
            "supporting_stats",
            "source_name",
            "source",
            "accessed_date",
            "is_sponsored_item",
            "reader_votes_count",
        ]

    def get_reader_votes_count(self, obj):
        if hasattr(obj, "votes_total"):
            return obj.votes_total
        return obj.reader_votes.count()


class ArticleAffiliateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AffiliateLink
        fields = [
            "id",
            "name",
            "product_name",
            "merchant",
            "slug",
            "description",
            "price_display",
            "currency",
            "image_url",
            "disclosure_text",
        ]


class ArticleListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    author = AuthorPublicSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    ranking_count = serializers.SerializerMethodField()
    article_type_display = serializers.CharField(source="get_article_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Article
        fields = [
            "id",
            "title",
            "slug",
            "subtitle",
            "article_type",
            "article_type_display",
            "introduction",
            "category",
            "author",
            "tags",
            "featured_image",
            "featured_image_alt",
            "thumbnail",
            "status",
            "status_display",
            "is_featured",
            "is_editors_pick",
            "is_trending",
            "is_demo_content",
            "is_sponsored",
            "sponsor_name",
            "ai_generated",
            "published_at",
            "updated_at",
            "scheduled_for",
            "reading_time",
            "views",
            "likes",
            "shares",
            "ranking_count",
        ]

    def get_ranking_count(self, obj):
        if hasattr(obj, "ranking_items_count"):
            return obj.ranking_items_count
        return obj.ranking_items.count()


class ArticleDetailSerializer(ArticleListSerializer):
    subcategory = SubcategorySerializer(read_only=True)
    ranking_items = RankingItemSerializer(many=True, read_only=True)
    sections = ArticleSectionSerializer(many=True, read_only=True)
    sources = ArticleSourceSerializer(many=True, read_only=True)
    affiliate_links = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    is_saved = serializers.SerializerMethodField()
    user_voted_item_id = serializers.SerializerMethodField()

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + [
            "subcategory",
            "content",
            "conclusion",
            "ranking_criteria",
            "featured_image_credit",
            "seo_title",
            "meta_description",
            "keywords",
            "canonical_url",
            "allow_reader_voting",
            "allow_comments",
            "ai_provider_used",
            "social_content",
            "approved_at",
            "ranking_items",
            "sections",
            "sources",
            "affiliate_links",
            "comments_count",
            "is_liked",
            "is_saved",
            "user_voted_item_id",
        ]

    def get_affiliate_links(self, obj):
        qs = obj.affiliate_links.filter(is_active=True)
        return ArticleAffiliateSerializer(qs, many=True).data

    def get_comments_count(self, obj):
        return obj.comments.filter(status="published").count()

    def get_is_liked(self, obj):
        req = self.context.get("request")
        if req and req.user.is_authenticated:
            return obj.article_likes.filter(user=req.user).exists()
        return False

    def get_is_saved(self, obj):
        req = self.context.get("request")
        if req and req.user.is_authenticated:
            return obj.saved_by.filter(user=req.user).exists()
        return False

    def get_user_voted_item_id(self, obj):
        req = self.context.get("request")
        if req and req.user.is_authenticated:
            vote = obj.reader_votes.filter(user=req.user).first()
            return str(vote.ranking_item_id) if vote else None
        return None


class RankingItemWriteSerializer(serializers.Serializer):
    number = serializers.IntegerField(min_value=1, max_value=50)
    title = serializers.CharField(max_length=255)
    subtitle = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    image = serializers.URLField(max_length=600, required=False, allow_blank=True, default="")
    image_alt = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    image_credit = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    description = serializers.CharField()
    key_facts = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    supporting_stats = serializers.DictField(required=False, default=dict)
    source_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    source = serializers.URLField(max_length=600, required=False, allow_blank=True, default="")
    is_sponsored_item = serializers.BooleanField(required=False, default=False)


class ArticleSourceWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    publisher = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    url = serializers.URLField(max_length=600)
    published_date = serializers.DateField(required=False, allow_null=True)
    accessed_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    is_authoritative = serializers.BooleanField(required=False, default=True)


class ArticleWriteSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category", required=False
    )
    category_slug = serializers.SlugField(write_only=True, required=False)
    tag_names = serializers.ListField(
        child=serializers.CharField(max_length=80), write_only=True, required=False
    )
    ranking_items = RankingItemWriteSerializer(many=True, write_only=True, required=False)
    sources = ArticleSourceWriteSerializer(many=True, write_only=True, required=False)
    change_summary = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Article
        fields = [
            "title",
            "slug",
            "subtitle",
            "article_type",
            "introduction",
            "content",
            "conclusion",
            "ranking_criteria",
            "category_id",
            "category_slug",
            "subcategory",
            "author",
            "featured_image",
            "featured_image_alt",
            "featured_image_credit",
            "thumbnail",
            "seo_title",
            "meta_description",
            "keywords",
            "canonical_url",
            "status",
            "is_featured",
            "is_editors_pick",
            "is_trending",
            "is_demo_content",
            "is_sponsored",
            "sponsor_name",
            "allow_reader_voting",
            "allow_comments",
            "reading_time",
            "social_content",
            "tag_names",
            "ranking_items",
            "sources",
            "change_summary",
        ]
        extra_kwargs = {
            "slug": {"required": False, "allow_blank": True},
            "author": {"required": False, "allow_null": True},
        }

    def validate(self, attrs):
        cat_slug = attrs.pop("category_slug", None)
        if cat_slug and "category" not in attrs:
            cat = Category.objects.filter(slug=cat_slug).first()
            if not cat:
                raise serializers.ValidationError({"category_slug": "Category not found."})
            attrs["category"] = cat
        if not self.instance and "category" not in attrs:
            raise serializers.ValidationError({"category_id": "A category is required."})
        return attrs


class ArticleRevisionSerializer(serializers.ModelSerializer):
    edited_by_email = serializers.EmailField(source="edited_by.email", read_only=True, default="")
    edited_by_name = serializers.CharField(source="edited_by.full_name", read_only=True, default="")

    class Meta:
        model = ArticleRevision
        fields = [
            "id",
            "version_number",
            "title",
            "subtitle",
            "status_at_revision",
            "change_summary",
            "edited_by_email",
            "edited_by_name",
            "created_at",
        ]


class TopicIdeaSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default="")
    category_slug = serializers.CharField(source="category.slug", read_only=True, default="")

    class Meta:
        model = TopicIdea
        fields = [
            "id",
            "topic",
            "category",
            "category_name",
            "category_slug",
            "description",
            "target_audience",
            "search_intent",
            "trend_score",
            "priority",
            "status",
            "region_focus",
            "topic_type",
            "seo_headlines",
            "suggested_date",
            "suggester_name",
            "suggester_email",
            "is_reader_suggestion",
            "created_at",
        ]


class ReaderTopicSuggestionSerializer(serializers.Serializer):
    topic = serializers.CharField(max_length=255)
    category_slug = serializers.SlugField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    suggester_name = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    suggester_email = serializers.EmailField(required=False, allow_blank=True, default="")
    region_focus = serializers.ChoiceField(
        choices=["global", "africa", "nigeria"], required=False, default="global"
    )


class ResearchReportSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default="")

    class Meta:
        model = ResearchReport
        fields = [
            "id",
            "topic_idea",
            "title",
            "category",
            "category_name",
            "ranking_criteria",
            "research_questions",
            "summary",
            "findings",
            "conflicting_data",
            "extracted_statistics",
            "missing_evidence",
            "sources",
            "accessed_date",
            "human_approved",
            "approved_by",
            "approved_at",
            "created_at",
            "updated_at",
        ]


class PublishingScheduleSerializer(serializers.ModelSerializer):
    article_title = serializers.CharField(source="article.title", read_only=True)
    article_slug = serializers.CharField(source="article.slug", read_only=True)
    category_name = serializers.CharField(source="article.category.name", read_only=True)

    class Meta:
        model = PublishingSchedule
        fields = [
            "id",
            "article",
            "article_title",
            "article_slug",
            "category_name",
            "scheduled_for",
            "status",
            "notes",
            "executed_at",
            "created_at",
        ]
