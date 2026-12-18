"""Audit logging utility for compliance and security traceability."""

import json
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def record_audit_log(
    db: Session,
    *,
    user_id: Optional[int],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[dict[str, Any] | str] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """Persist an audit log entry."""
    serialized_details: Optional[str]
    if isinstance(details, dict):
        serialized_details = json.dumps(details, default=str)
    else:
        serialized_details = details

    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=serialized_details,
        ip_address=ip_address,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
