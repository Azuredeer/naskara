import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditLog


def record(db: Session, *, action: str, entity_type: str, entity_id: uuid.UUID | None = None,
           actor_id: uuid.UUID | None = None, ip: str | None = None, **metadata: Any) -> None:
    """Catat kejadian penting di transaksi yang sama dengan perubahan datanya."""
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id,
                    ip=ip, metadata_=metadata))
