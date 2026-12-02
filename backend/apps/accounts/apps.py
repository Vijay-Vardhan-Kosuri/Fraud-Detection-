from django.apps import AppConfig

class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"

# RBAC accounts app registers Role, Permission, and PermissionChangeHistory
