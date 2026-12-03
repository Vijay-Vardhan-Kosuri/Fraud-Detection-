from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from apps.accounts.views import (
    ChangePasswordView,
    ForgotPasswordView,
    LoginActivityViewSet,
    LoginView,
    LogoutView,
    PermissionChangeHistoryViewSet,
    PermissionViewSet,
    ProfileView,
    ResetPasswordView,
    RoleViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="users")
router.register("roles", RoleViewSet, basename="roles")
router.register("permissions", PermissionViewSet, basename="permissions")
router.register("login-history", LoginActivityViewSet, basename="login-history")
router.register("permission-history", PermissionChangeHistoryViewSet, basename="permission-history")

urlpatterns = [
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", ProfileView.as_view(), name="auth-profile"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("", include(router.urls)),
]

# Auth URL patterns: login, logout, token/refresh, me, change-password, forgot/reset-password
