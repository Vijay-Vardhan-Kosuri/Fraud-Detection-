from django.contrib.auth.models import AbstractUser
from django.db import models
from apps.core.constants import ROLE_CHOICES, ROLE_FRAUD_ANALYST
from apps.core.models import TimeStampedModel


class Permission(TimeStampedModel):
    codename = models.CharField(max_length=100, unique=True, db_index=True)
    description = models.CharField(max_length=255)
    category = models.CharField(max_length=64, db_index=True)

    class Meta:
        db_table = "permissions"
        ordering = ["category", "codename"]

    def __str__(self):
        return self.codename


class Role(TimeStampedModel):
    code = models.CharField(max_length=40, unique=True, db_index=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_system_role = models.BooleanField(default=True)
    permissions = models.ManyToManyField(
        Permission,
        through="RolePermission",
        related_name="roles",
    )

    class Meta:
        db_table = "roles"
        ordering = ["name"]

    def __str__(self):
        return self.name


class RolePermission(TimeStampedModel):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="permission_roles")
    granted_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        db_table = "role_permissions"
        unique_together = ("role", "permission")


class User(AbstractUser):
    id = models.BigAutoField(primary_key=True)
    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=150)
    institution = models.ForeignKey(
        "institutions.Institution",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="users",
    )
    primary_role = models.CharField(
        max_length=40,
        choices=ROLE_CHOICES,
        default=ROLE_FRAUD_ANALYST,
        db_index=True,
    )
    department = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    password_changed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "full_name"]

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} <{self.email}> [{self.primary_role}]"

    def get_effective_permissions(self) -> set:
        role_codes = set(
            UserRole.objects.filter(user=self, is_active=True).values_list("role__code", flat=True)
        )
        role_codes.add(self.primary_role)
        perms = set(
            RolePermission.objects.filter(role__code__in=role_codes).values_list(
                "permission__codename", flat=True
            )
        )
        return perms


class UserRole(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="assigned_users")
    assigned_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_user_roles",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "user_roles"
        unique_together = ("user", "role")


class PermissionChangeHistory(TimeStampedModel):
    ACTION_GRANT = "GRANT"
    ACTION_REVOKE = "REVOKE"
    ACTION_ROLE_CHANGE = "ROLE_CHANGE"

    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="permission_changes_made")
    target_role = models.ForeignKey(Role, null=True, blank=True, on_delete=models.SET_NULL)
    target_user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=32)
    details = models.JSONField(default=dict)

    class Meta:
        db_table = "permission_change_history"
        ordering = ["-created_at"]


class LoginActivity(TimeStampedModel):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="login_activities")
    email_attempted = models.EmailField(db_index=True)
    success = models.BooleanField(default=False, db_index=True)
    failure_reason = models.CharField(max_length=150, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "login_activities"
        ordering = ["-created_at"]


class PasswordResetToken(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_tokens")
    token_hash = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "password_reset_tokens"
        ordering = ["-created_at"]

# Custom User lockout telemetry tracks failed_login_attempts and locked_until
