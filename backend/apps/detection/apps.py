from django.apps import AppConfig

class DetectionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.detection"

# ML configuration & evaluation registry separates TRAIN/VALIDATION/TEST metrics
