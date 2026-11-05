"""Transactional append-only audit and outbox write contract."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import psycopg


@dataclass(frozen=True, slots=True)
class AuditOutboxReceipt:
    audit_event_id: UUID
    outbox_event_id: UUID
    created: bool


def append_audit_outbox(
    connection: psycopg.Connection,
    *,
    event_key: UUID,
    request_id: UUID,
    event_type: str,
    subject_type: str,
    subject_id: UUID,
    legal_entity_id: UUID | None = None,
) -> AuditOutboxReceipt:
    """Append an event using an already tenant-bound transaction.

    Call this on the same connection and transaction as the domain write. The
    database derives actor and tenant from the verified transaction context.
    The event envelope intentionally contains identifiers only, never documents,
    credentials, contact details, or arbitrary JSON payloads.
    """
    row = connection.execute(
        """
        SELECT audit_id, outbox_id, was_created
        FROM public.sima_record_audit_outbox(%s, %s, %s, %s, %s, %s)
        """,
        (event_key, request_id, event_type, subject_type, subject_id, legal_entity_id),
    ).fetchone()
    if row is None:
        raise RuntimeError("audit/outbox procedure returned no receipt")
    return AuditOutboxReceipt(
        audit_event_id=row[0],
        outbox_event_id=row[1],
        created=bool(row[2]),
    )
