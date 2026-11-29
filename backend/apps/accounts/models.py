import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class Role(TimeStampedModel):
    SUPER_ADMIN = "super_admin"
    ADMIN = "administrator"
    EDITOR = "editor"
    AUTHOR = "author"
    CONTRIBUTOR = "contributor"
    READER = "registered_reader"

    ROLE_CHOICES = [
        (SUPER_ADMIN, "Super Admin"),
        (ADMIN, "Administrator"),
        (EDITOR, "Editor"),
        (AUTHOR, "Author"),
        (CONTRIBUTOR, "Contributor"),
        (READER, "Registered Reader"),
    ]

    slug = models.SlugField(max_length=50, unique=True, choices=ROLE_CHOICES)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    permissions = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address.")
        email = self.normalize_email(email).lower()
        username = extra_fields.pop("username", None)
        if not username:
            base = email.split("@")[0][:24]
            username = f"{base}_{uuid.uuid4().hex[:6]}"
        user = self.model(email=email, username=username, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("email_verified", True)
        role, _ = Role.objects.get_or_create(
            slug=Role.SUPER_ADMIN,
            defaults={"name": "Super Admin", "description": "Full platform control"},
        )
        extra_fields.setdefault("role", role)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    username = models.CharField(max_length=60, unique=True, db_index=True)
    first_name = models.CharField(max_length=80, blank=True)
    last_name = models.CharField(max_length=80, blank=True)
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    email_verified = models.BooleanField(default=False)
    email_verification_token = models.UUIDField(default=uuid.uuid4, editable=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    last_activity_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        ordering = ["-date_joined"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["is_active", "date_joined"]),
        ]

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        name = f"{self.first_name} {self.last_name}".strip()
        return name or self.username

    @property
    def role_slug(self):
        if self.is_superuser:
            return Role.SUPER_ADMIN
        return self.role.slug if self.role else Role.READER

    def has_editorial_access(self):
        return self.role_slug in {
            Role.SUPER_ADMIN,
            Role.ADMIN,
            Role.EDITOR,
            Role.AUTHOR,
            Role.CONTRIBUTOR,
        }

    def can_publish(self):
        return self.role_slug in {Role.SUPER_ADMIN, Role.ADMIN, Role.EDITOR}

    def is_admin_role(self):
        return self.role_slug in {Role.SUPER_ADMIN, Role.ADMIN}


class UserProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    bio = models.TextField(blank=True)
    job_title = models.CharField(max_length=120, blank=True)
    avatar_url = models.URLField(max_length=500, blank=True)
    location = models.CharField(max_length=120, blank=True)
    country = models.CharField(max_length=80, blank=True)
    website_url = models.URLField(max_length=500, blank=True)
    twitter_handle = models.CharField(max_length=80, blank=True)
    linkedin_url = models.URLField(max_length=500, blank=True)
    followed_categories = models.ManyToManyField(
        "content.Category",
        blank=True,
        related_name="followers",
    )
    preferred_currency = models.CharField(max_length=10, default="USD")
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    push_device_token = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"Profile({self.user.email})"
