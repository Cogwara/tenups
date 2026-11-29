from django.db.models import Count, Q
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import Role, User
from apps.accounts.permissions import IsAdminRole
from apps.accounts.serializers import (
    AdminUserUpdateSerializer,
    AuthorPublicSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    RoleSerializer,
    UserSerializer,
)
from apps.accounts.services import (
    get_tokens_for_user,
    register_reader,
    request_password_reset,
    update_user_profile,
)
from apps.analytics.services import log_audit


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, tokens = register_reader(serializer.validated_data)
        log_audit(user, "user_register", "User", str(user.id), f"Registered reader {user.email}", request=request)
        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        tokens = get_tokens_for_user(user)
        log_audit(user, "user_login", "User", str(user.id), f"User login {user.email}", request=request)
        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_200_OK,
        )


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_audit(request.user, "user_logout", "User", str(request.user.id), "User logged out", request=request)
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class PasswordResetView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_password_reset(serializer.validated_data["email"])
        return Response(
            {"detail": "If an account exists with that email, password recovery instructions have been sent."},
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = update_user_profile(request.user, serializer.validated_data)
        return Response(UserSerializer(user).data)


class PublicAuthorListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = AuthorPublicSerializer

    def get_queryset(self):
        return (
            User.objects.select_related("profile", "role")
            .filter(
                role__slug__in=[
                    Role.SUPER_ADMIN,
                    Role.ADMIN,
                    Role.EDITOR,
                    Role.AUTHOR,
                    Role.CONTRIBUTOR,
                ],
                is_active=True,
            )
            .annotate(
                articles_count=Count(
                    "articles", filter=Q(articles__status="published"), distinct=True
                )
            )
            .order_by("-articles_count", "first_name")
        )


class AdminUserListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = UserSerializer

    def get_queryset(self):
        qs = User.objects.select_related("role", "profile").order_by("-date_joined")
        role_slug = self.request.query_params.get("role")
        q = self.request.query_params.get("q")
        if role_slug:
            qs = qs.filter(role__slug=role_slug)
        if q:
            qs = qs.filter(
                Q(email__icontains=q)
                | Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
            )
        return qs


class AdminUserDetailView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request, user_id):
        user = generics.get_object_or_404(User.objects.select_related("role", "profile"), id=user_id)
        return Response(UserSerializer(user).data)

    def patch(self, request, user_id):
        user = generics.get_object_or_404(User, id=user_id)
        serializer = AdminUserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if "role_slug" in data:
            role, _ = Role.objects.get_or_create(
                slug=data["role_slug"], defaults={"name": dict(Role.ROLE_CHOICES)[data["role_slug"]]}
            )
            user.role = role
            user.is_staff = data["role_slug"] in (Role.SUPER_ADMIN, Role.ADMIN, Role.EDITOR)
        for field in ("is_active", "email_verified", "first_name", "last_name"):
            if field in data:
                setattr(user, field, data[field])
        user.save()
        log_audit(
            request.user,
            "user_update",
            "User",
            str(user.id),
            f"Updated user {user.email}",
            changes=data,
            request=request,
        )
        return Response(UserSerializer(user).data)


class AdminRoleListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = RoleSerializer
    queryset = Role.objects.all()
    pagination_class = None
