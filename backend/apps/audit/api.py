from core.api_utils import make_serializer, make_viewset

from .models import AuditTrail

AuditTrailSerializer = make_serializer(AuditTrail, read_only=["id_audit", "date_audit"])

AuditTrailViewSet = make_viewset(
    AuditTrail,
    AuditTrailSerializer,
    privilege="AUDIT_TRAIL",
    search=["table_audit", "auteur"],
    filter_fields=["action", "table_audit"],
    ordering=["-date_audit"],
)