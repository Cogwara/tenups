from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role, User, UserProfile
from apps.content.models import Category


def get_tokens_for_user(user: User) -> dict:
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


@transaction.atomic
def register_reader(validated_data: dict) -> tuple[User, dict]:
    reader_role, _ = Role.objects.get_or_create(
        slug=Role.READER,
        defaults={"name": "Registered Reader", "description": "TENUPS reader account"},
    )
    user = User.objects.create_user(
        email=validated_data["email"],
        password=validated_data["password"],
        username=validated_data.get("username") or None,
        first_name=validated_data.get("first_name", ""),
        last_name=validated_data.get("last_name", ""),
        role=reader_role,
    )
    UserProfile.objects.get_or_create(user=user)
    # Send verification email (console backend in dev, SMTP in prod)
    send_mail(
        subject="Welcome to TENUPS — Verify Your Email",
        message=(
            f"Hi {user.full_name},\n\n"
            f"Welcome to TENUPS (The World, Ranked). "
            f"Your verification token is: {user.email_verification_token}\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return user, get_tokens_for_user(user)


def request_password_reset(email: str) -> None:
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if not user:
        return
    send_mail(
        subject="TENUPS Password Recovery",
        message=(
            f"Hi {user.full_name},\n\n"
            f"We received a password reset request for your TENUPS account. "
            f"Use your recovery link at {settings.SITE_URL}/reset-password.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )


@transaction.atomic
def update_user_profile(user: User, validated_data: dict) -> User:
    profile, _ = UserProfile.objects.get_or_create(user=user)
    for field in ("first_name", "last_name"):
        if field in validated_data:
            setattr(user, field, validated_data[field])
    user.save()

    profile_fields = [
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
    ]
    for field in profile_fields:
        if field in validated_data:
            setattr(profile, field, validated_data[field])
    profile.save()

    if "followed_category_slugs" in validated_data:
        cats = Category.objects.filter(slug__in=validated_data["followed_category_slugs"])
        profile.followed_categories.set(cats)

    return user
