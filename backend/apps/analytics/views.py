from django.db import connection
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEditorialStaff
from apps.analytics.models import AuditLog
from apps.analytics.services import get_admin_dashboard_metrics, get_detailed_analytics


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True, default="system")

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "user_email",
            "action",
            "resource_type",
            "resource_id",
            "summary",
            "changes",
            "ip_address",
            "created_at",
        ]


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = []

    def get(self, request):
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            db_ok = False
        return Response(
            {
                "status": "healthy" if db_ok else "degraded",
                "service": "tenups-api",
                "version": "1.0.0",
                "database": "connected" if db_ok else "error",
                "timestamp": timezone.now().isoformat(),
            },
            status=200 if db_ok else 503,
        )


class AdminDashboardView(APIView):
    permission_classes = [IsEditorialStaff]

    def get(self, request):
        return Response(get_admin_dashboard_metrics())


class AdminAnalyticsView(APIView):
    permission_classes = [IsEditorialStaff]

    def get(self, request):
        return Response(get_detailed_analytics())


class AdminAuditLogListView(generics.ListAPIView):
    permission_classes = [IsEditorialStaff]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related("user").all()
