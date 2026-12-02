
from sqlalchemy.orm import Session

from backend.models.audit import AuditLog


def record_audit(
    db: Session,
    action: str,
    status: str,
    description: str,
    user_id: int | None = None
) -> AuditLog:

    entry = AuditLog(
        user_id=user_id,
        action=action,
        status=status,
        description=description
    )

    db.add(entry)

    return entry
