import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import (
    LoginActivity,
    PasswordResetToken,
    Permission,
    PermissionChangeHistory,
    Role,
    RolePermission,
    User,
    UserRole,
)
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginActivitySerializer,
    LoginSerializer,
    PermissionChangeHistorySerializer,
    PermissionSerializer,
    ResetPasswordSerializer,
    RoleSerializer,
    UserCreateSerializer,
    UserSerializer,
)
from apps.audit.utils import record_audit_log
from apps.core.constants import ROLE_INSTITUTION_ADMIN, ROLE_SUPER_ADMIN
from apps.core.permissions import HasRBACPermission, IsSuperAdmin
from apps.notifications.utils import create_notification


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]
        ip_addr = getattr(request, "client_ip", "0.0.0.0")
        ua = request.META.get("HTTP_USER_AGENT", "")[:250]

        user = User.objects.filter(email__iexact=email).select_related("institution").first()
        if not user:
            LoginActivity.objects.create(
                email_attempted=email,
                success=False,
                failure_reason="Invalid credentials",
                ip_address=ip_addr,
                user_agent=ua,
            )
            record_audit_log(
                request=request,
                action="LOGIN_FAILED",
                resource="Auth",
                status="FAILED",
                metadata={"email": email, "reason": "unknown_user"},
            )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if user.locked_until and user.locked_until > timezone.now():
            LoginActivity.objects.create(
                user=user,
                email_attempted=email,
                success=False,
                failure_reason="Account temporarily locked due to repeated failed attempts",
                ip_address=ip_addr,
                user_agent=ua,
            )
            return Response(
                {"detail": "Account temporarily locked due to failed login attempts. Try again later."},
                status=status.HTTP_423_LOCKED,
            )

        if not user.is_active:
            LoginActivity.objects.create(
                user=user,
                email_attempted=email,
                success=False,
                failure_reason="Account deactivated",
                ip_address=ip_addr,
                user_agent=ua,
            )
            return Response({"detail": "User account is deactivated. Contact your administrator."}, status=status.HTTP_403_FORBIDDEN)

        if not user.check_password(password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
                user.locked_until = timezone.now() + timedelta(minutes=settings.LOCKOUT_MINUTES)
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            LoginActivity.objects.create(
                user=user,
                email_attempted=email,
                success=False,
                failure_reason="Incorrect password",
                ip_address=ip_addr,
                user_agent=ua,
            )
            record_audit_log(
                request=request,
                actor=user,
                action="LOGIN_FAILED",
                resource="Auth",
                resource_id=str(user.id),
                status="FAILED",
                metadata={"attempts": user.failed_login_attempts},
            )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_ip = ip_addr
        user.last_login = timezone.now()
        user.save(update_fields=["failed_login_attempts", "locked_until", "last_login_ip", "last_login"])

        refresh = RefreshToken.for_user(user)
        LoginActivity.objects.create(
            user=user,
            email_attempted=email,
            success=True,
            ip_address=ip_addr,
            user_agent=ua,
        )
        record_audit_log(
            request=request,
            actor=user,
            action="LOGIN_SUCCESS",
            resource="Auth",
            resource_id=str(user.id),
        )

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            }
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        record_audit_log(request=request, action="LOGOUT", resource="Auth", resource_id=str(request.user.id))
        return Response({"detail": "Logged out successfully."})


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        allowed = {"full_name", "phone", "department"}
        data = {k: v for k, v in request.data.items() if k in allowed}
        for k, v in data.items():
            setattr(request.user, k, v)
        request.user.save()
        record_audit_log(request=request, action="PROFILE_UPDATED", resource="User", resource_id=str(request.user.id))
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.password_changed_at = timezone.now()
        request.user.save(update_fields=["password", "password_changed_at"])
        record_audit_log(request=request, action="PASSWORD_CHANGED", resource="User", resource_id=str(request.user.id))
        return Response({"detail": "Password updated successfully."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        reset_token_plain = None
        if user:
            reset_token_plain = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(reset_token_plain.encode()).hexdigest()
            PasswordResetToken.objects.create(
                user=user,
                token_hash=token_hash,
                expires_at=timezone.now() + timedelta(hours=1),
            )
            record_audit_log(
                request=request,
                actor=user,
                action="PASSWORD_RESET_REQUESTED",
                resource="Auth",
                resource_id=str(user.id),
            )
        payload = {"detail": "If an active account exists for this email, password reset instructions have been generated."}
        if settings.DEBUG and reset_token_plain:
            payload["dev_reset_token"] = reset_token_plain
        return Response(payload)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_hash = hashlib.sha256(serializer.validated_data["token"].encode()).hexdigest()
        prt = PasswordResetToken.objects.filter(
            token_hash=token_hash, used_at__isnull=True, expires_at__gt=timezone.now()
        ).select_related("user").first()
        if not prt:
            return Response({"detail": "Invalid or expired reset token."}, status=status.HTTP_400_BAD_REQUEST)

        prt.user.set_password(serializer.validated_data["new_password"])
        prt.user.password_changed_at = timezone.now()
        prt.user.failed_login_attempts = 0
        prt.user.locked_until = None
        prt.user.save()
        prt.used_at = timezone.now()
        prt.save(update_fields=["used_at"])
        record_audit_log(request=request, actor=prt.user, action="PASSWORD_RESET_COMPLETED", resource="Auth", resource_id=str(prt.user.id))
        return Response({"detail": "Password has been reset. You may now sign in."})


class UserViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "users.view",
        "retrieve": "users.view",
        "create": ["users.manage_all", "users.manage_institution"],
        "update": ["users.manage_all", "users.manage_institution"],
        "partial_update": ["users.manage_all", "users.manage_institution"],
        "destroy": "users.manage_all",
        "toggle_active": ["users.manage_all", "users.manage_institution"],
    }
    search_fields = ["email", "full_name", "username", "department"]
    filterset_fields = ["primary_role", "is_active", "institution"]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    def get_queryset(self):
        user = self.request.user
        qs = User.objects.select_related("institution").all()
        if user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser:
            return qs
        if user.institution_id:
            return qs.filter(institution_id=user.institution_id)
        return qs.filter(id=user.id)

    def perform_create(self, serializer):
        actor = self.request.user
        target_role = serializer.validated_data.get("primary_role")
        target_inst = serializer.validated_data.get("institution")

        if actor.primary_role != ROLE_SUPER_ADMIN and not actor.is_superuser:
            if target_role == ROLE_SUPER_ADMIN:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Institution Administrators cannot create Super Admin accounts.")
            if target_role == ROLE_INSTITUTION_ADMIN:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Only Super Admin can provision Institution Administrator accounts.")
            target_inst = actor.institution

        created_user = serializer.save(institution=target_inst)
        role_obj = Role.objects.filter(code=created_user.primary_role).first()
        if role_obj:
            UserRole.objects.get_or_create(user=created_user, role=role_obj, defaults={"assigned_by": actor})
        record_audit_log(
            request=self.request,
            action="USER_CREATED",
            resource="User",
            resource_id=str(created_user.id),
            institution=created_user.institution,
            metadata={"email": created_user.email, "role": created_user.primary_role},
        )
        create_notification(
            recipient=created_user,
            institution=created_user.institution,
            category="ADMIN_CHANGE",
            title="Welcome to FraudGuard",
            message=f"Your account was provisioned with role {created_user.primary_role}.",
        )

    def perform_update(self, serializer):
        actor = self.request.user
        instance = self.get_object()
        old_role = instance.primary_role
        new_role = serializer.validated_data.get("primary_role", old_role)
        if actor.primary_role != ROLE_SUPER_ADMIN and not actor.is_superuser:
            if instance.institution_id != actor.institution_id or new_role == ROLE_SUPER_ADMIN:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Unauthorized user modification.")
        updated = serializer.save()
        if old_role != updated.primary_role:
            PermissionChangeHistory.objects.create(
                actor=actor,
                target_user=updated,
                action=PermissionChangeHistory.ACTION_ROLE_CHANGE,
                details={"from_role": old_role, "to_role": updated.primary_role},
            )
        record_audit_log(
            request=self.request,
            action="USER_UPDATED",
            resource="User",
            resource_id=str(updated.id),
            institution=updated.institution,
            metadata={"email": updated.email, "role": updated.primary_role, "is_active": updated.is_active},
        )

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        target = self.get_object()
        if target.id == request.user.id:
            return Response({"detail": "You cannot deactivate your own active session."}, status=status.HTTP_400_BAD_REQUEST)
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        record_audit_log(
            request=request,
            action="USER_STATUS_CHANGED",
            resource="User",
            resource_id=str(target.id),
            institution=target.institution,
            metadata={"is_active": target.is_active},
        )
        return Response(UserSerializer(target).data)


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.prefetch_related("permissions").all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "users.view",
        "retrieve": "users.view",
        "create": "roles.manage",
        "update": "roles.manage",
        "partial_update": "roles.manage",
        "destroy": "roles.manage",
        "update_permissions": "roles.manage",
    }

    @action(detail=True, methods=["post"])
    def update_permissions(self, request, pk=None):
        role = self.get_object()
        codenames = request.data.get("permission_codenames", [])
        perms = list(Permission.objects.filter(codename__in=codenames))
        old_codes = set(role.permissions.values_list("codename", flat=True))
        new_codes = {p.codename for p in perms}

        RolePermission.objects.filter(role=role).delete()
        for perm in perms:
            RolePermission.objects.create(role=role, permission=perm, granted_by=request.user)

        PermissionChangeHistory.objects.create(
            actor=request.user,
            target_role=role,
            action=PermissionChangeHistory.ACTION_GRANT,
            details={"added": sorted(new_codes - old_codes), "removed": sorted(old_codes - new_codes)},
        )
        record_audit_log(
            request=request,
            action="ROLE_PERMISSIONS_UPDATED",
            resource="Role",
            resource_id=str(role.id),
            metadata={"role": role.code, "permission_count": len(perms)},
        )
        return Response(RoleSerializer(role).data)


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    required_permission = "users.view"
    pagination_class = None


class LoginActivityViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LoginActivitySerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["success", "email_attempted"]

    def get_queryset(self):
        user = self.request.user
        qs = LoginActivity.objects.select_related("user").all()
        if user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser:
            return qs
        if "audit.view" in user.get_effective_permissions() and user.institution_id:
            return qs.filter(user__institution_id=user.institution_id)
        return qs.filter(user=user)


class PermissionChangeHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PermissionChangeHistory.objects.select_related("actor", "target_role", "target_user").all()
    serializer_class = PermissionChangeHistorySerializer
    permission_classes = [IsAuthenticated, IsSuperAdmin]

# SHA-256 hashed reset tokens ensure raw tokens are never stored at rest
