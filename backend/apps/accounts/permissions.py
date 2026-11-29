from rest_framework.permissions import BasePermission
from apps.accounts.models import Role


class IsEditorialStaff(BasePermission):
    """Super Admin, Administrator, Editor, Author, or Contributor."""

    message = "Editorial staff access is required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_editorial_access()
        )


class CanPublishContent(BasePermission):
    """Super Admin, Administrator, or Editor."""

    message = "Editor or Administrator privileges are required to approve, schedule, or publish content."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.can_publish()
        )


class IsAdminRole(BasePermission):
    """Super Admin or Administrator."""

    message = "Administrator privileges are required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_admin_role()
        )


class IsSuperAdmin(BasePermission):
    message = "Super Admin privileges are required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role_slug == Role.SUPER_ADMIN
        )
