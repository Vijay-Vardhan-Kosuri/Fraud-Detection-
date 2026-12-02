from apps.audit.models import AuditLog


def record_audit_log(
    *,
    request=None,
    actor=None,
    action: str,
    resource: str,
    resource_id: str = "",
    institution=None,
    status: str = "SUCCESS",
    metadata: dict | None = None,
):
    user = actor or (request.user if request and getattr(request, "user", None) and request.user.is_authenticated else None)
    ip_addr = getattr(request, "client_ip", None) if request else None
    inst = institution or (user.institution if user and getattr(user, "institution", None) else None)

    return AuditLog.objects.create(
        actor=user,
        actor_email=user.email if user else (metadata or {}).get("email", ""),
        actor_role=user.primary_role if user else "",
        institution=inst,
        action=action,
        resource=resource,
        resource_id=str(resource_id or ""),
        ip_address=ip_addr,
        status=status,
        metadata=metadata or {},
    )
