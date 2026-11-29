from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role, User, UserProfile


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "slug", "name", "description", "permissions"]


class UserProfileSerializer(serializers.ModelSerializer):
    followed_category_slugs = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "bio",
            "job_title",
            "avatar_url",
            "location",
            "country",
            "website_url",
            "twitter_handle",
            "linkedin_url",
            "preferred_currency",
            "email_notifications",
            "push_notifications",
            "push_device_token",
            "followed_category_slugs",
        ]

    def get_followed_category_slugs(self, obj):
        return list(obj.followed_categories.values_list("slug", flat=True))


class AuthorPublicSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    bio = serializers.CharField(source="profile.bio", read_only=True, default="")
    job_title = serializers.CharField(source="profile.job_title", read_only=True, default="")
    avatar_url = serializers.CharField(source="profile.avatar_url", read_only=True, default="")
    location = serializers.CharField(source="profile.location", read_only=True, default="")
    twitter_handle = serializers.CharField(source="profile.twitter_handle", read_only=True, default="")
    articles_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "bio",
            "job_title",
            "avatar_url",
            "location",
            "twitter_handle",
            "articles_count",
        ]


class UserSerializer(serializers.ModelSerializer):
    role = RoleSerializer(read_only=True)
    role_slug = serializers.ReadOnlyField()
    full_name = serializers.ReadOnlyField()
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "role_slug",
            "email_verified",
            "is_active",
            "date_joined",
            "last_activity_at",
            "profile",
        ]
        read_only_fields = ["id", "email_verified", "date_joined", "last_activity_at"]


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    username = serializers.CharField(max_length=60, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=80, required=False, allow_blank=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate_username(self, value):
        if value and User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get("email", "").lower()
        password = attrs.get("password", "")
        user = authenticate(username=email, password=password)
        if not user:
            raise serializers.ValidationError("Invalid email or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account has been deactivated.")
        user.last_activity_at = timezone.now()
        user.save(update_fields=["last_activity_at"])
        attrs["user"] = user
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def save(self):
        token = RefreshToken(self.validated_data["refresh"])
        token.blacklist()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
    bio = serializers.CharField(required=False, allow_blank=True)
    job_title = serializers.CharField(max_length=120, required=False, allow_blank=True)
    avatar_url = serializers.URLField(max_length=500, required=False, allow_blank=True)
    location = serializers.CharField(max_length=120, required=False, allow_blank=True)
    country = serializers.CharField(max_length=80, required=False, allow_blank=True)
    website_url = serializers.URLField(max_length=500, required=False, allow_blank=True)
    twitter_handle = serializers.CharField(max_length=80, required=False, allow_blank=True)
    linkedin_url = serializers.URLField(max_length=500, required=False, allow_blank=True)
    preferred_currency = serializers.ChoiceField(
        choices=["USD", "NGN", "GBP", "EUR"], required=False
    )
    email_notifications = serializers.BooleanField(required=False)
    push_notifications = serializers.BooleanField(required=False)
    push_device_token = serializers.CharField(max_length=255, required=False, allow_blank=True)
    followed_category_slugs = serializers.ListField(
        child=serializers.SlugField(), required=False
    )


class AdminUserUpdateSerializer(serializers.Serializer):
    role_slug = serializers.ChoiceField(
        choices=[c[0] for c in Role.ROLE_CHOICES], required=False
    )
    is_active = serializers.BooleanField(required=False)
    email_verified = serializers.BooleanField(required=False)
    first_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
