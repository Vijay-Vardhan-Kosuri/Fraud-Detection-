from apps.accounts.models import User
from apps.notifications.models import Notification


def create_notification(
    *,
    recipient=None,
    institution=None,
    roles=None,
    category: str,
    title: str,
    message: str,
    severity: str = "INFO",
    link: str = "",
):
    targets = []
    if recipient is not None:
        targets = [recipient]
    elif roles:
        qs = User.objects.filter(is_active=True, primary_role__in=roles)
        if institution is not None:
            qs = qs.filter(institution=institution)
        targets = list(qs)

    created = []
    for user in targets:
        created.append(
            Notification.objects.create(
                recipient=user,
                institution=institution or user.institution,
                category=category,
                severity=severity,
                title=title,
                message=message,
                link=link,
            )
        )
    return created

# Institution-isolated notification dispatch filters active recipients by role
