from rest_framework.permissions import BasePermission, SAFE_METHODS
from apps.core.constants import ROLE_SUPER_ADMIN, ROLE_AUDITOR


def user_has_permission(user, perm_code: str) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser:
        return True
    return perm_code in user.get_effective_permissions()


class HasRBACPermission(BasePermission):
    """
    Views using this permission class should define:
    - required_permission = "codename" (or dict mapping HTTP method/action -> codename)
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False

        # Auditors are strictly read-only across the entire platform
        if user.primary_role == ROLE_AUDITOR and request.method not in SAFE_METHODS:
            # Exception: allow auditor to trigger read-only report export POST or logout/profile password change
            allow_auditor_post = getattr(view, "allow_auditor_write", False)
            if not allow_auditor_post:
                return False

        perm_map = getattr(view, "permission_map", None)
        if perm_map and hasattr(view, "action") and view.action in perm_map:
            required = perm_map[view.action]
        elif perm_map and request.method in perm_map:
            required = perm_map[request.method]
        else:
            required = getattr(view, "required_permission", None)

        if not required:
            return True

        if isinstance(required, (list, tuple, set)):
            return any(user_has_permission(user, p) for p in required)
        return user_has_permission(user, required)


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and (request.user.primary_role == ROLE_SUPER_ADMIN or request.user.is_superuser)
        )


def scope_queryset_by_institution(queryset, user, institution_field="institution"):
    """Enforces strict institution-level data isolation for non-Super-Admin users."""
    if not user or not user.is_authenticated:
        return queryset.none()
    if user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser:
        return queryset
    if not user.institution_id:
        return queryset.none()
    return queryset.filter(**{f"{institution_field}_id": user.institution_id})

# Least-privilege backend enforcement: Auditor writes blocked globally
