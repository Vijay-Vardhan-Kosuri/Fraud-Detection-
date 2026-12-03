from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from apps.accounts.models import (
    LoginActivity,
    Permission,
    PermissionChangeHistory,
    Role,
    User,
)


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "codename", "description", "category"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)
    permission_codenames = serializers.ListField(
        child=serializers.CharField(), write_only=True, required=False
    )

    class Meta:
        model = Role
        fields = ["id", "code", "name", "description", "is_system_role", "permissions", "permission_codenames"]


class UserSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True, default="")
    institution_code = serializers.CharField(source="institution.code", read_only=True, default="")
    effective_permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "full_name",
            "institution",
            "institution_name",
            "institution_code",
            "primary_role",
            "department",
            "phone",
            "is_active",
            "last_login",
            "last_login_ip",
            "failed_login_attempts",
            "locked_until",
            "created_at",
            "effective_permissions",
        ]
        read_only_fields = ["id", "last_login", "last_login_ip", "failed_login_attempts", "locked_until", "created_at"]

    def get_effective_permissions(self, obj):
        return sorted(obj.get_effective_permissions())


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "full_name",
            "password",
            "institution",
            "primary_role",
            "department",
            "phone",
            "is_active",
        ]

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class LoginActivitySerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.full_name", read_only=True, default="")
    user_role = serializers.CharField(source="user.primary_role", read_only=True, default="")

    class Meta:
        model = LoginActivity
        fields = [
            "id",
            "user",
            "user_name",
            "user_role",
            "email_attempted",
            "success",
            "failure_reason",
            "ip_address",
            "user_agent",
            "created_at",
        ]


class PermissionChangeHistorySerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default="")
    target_role_code = serializers.CharField(source="target_role.code", read_only=True, default="")
    target_user_email = serializers.CharField(source="target_user.email", read_only=True, default="")

    class Meta:
        model = PermissionChangeHistory
        fields = [
            "id",
            "actor_email",
            "target_role_code",
            "target_user_email",
            "action",
            "details",
            "created_at",
        ]

# Backend serializer contract: UserSerializer exposes sorted effective_permissions
