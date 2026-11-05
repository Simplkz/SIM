"""Restricted worker operations for the persistent outbox."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import psycopg


@dataclass(frozen=True, slots=True)
class ClaimedOutboxEvent:
    id: UUID
    tenant_id: UUID
    audit_event_id: UUID
    request_id: UUID
    event_type: str
    event_version: int
    subject_type: str
    subject_id: UUID
    attempt_count: int
    lease_token: UUID
    progress_percent: int


class OutboxWorkerStore:
    """Use a sima_worker connection; caller owns transaction and commit boundaries."""

    @staticmethod
    def claim(
        connection: psycopg.Connection,
        *,
        limit: int = 10,
        lease_seconds: int = 60,
    ) -> list[ClaimedOutboxEvent]:
        rows = connection.execute(
            "SELECT * FROM public.sima_claim_outbox_events(%s, %s)",
            (limit, lease_seconds),
        ).fetchall()
        return [ClaimedOutboxEvent(*row) for row in rows]

    @staticmethod
    def set_progress(
        connection: psycopg.Connection,
        event_id: UUID,
        lease_token: UUID,
        progress_percent: int,
    ) -> bool:
        return bool(connection.execute(
            "SELECT public.sima_update_outbox_progress(%s, %s, %s)",
            (event_id, lease_token, progress_percent),
        ).fetchone()[0])

    @staticmethod
    def record_inbox(
        connection: psycopg.Connection,
        consumer_name: str,
        event_id: UUID,
        lease_token: UUID,
    ) -> bool:
        return bool(connection.execute(
            "SELECT public.sima_record_inbox_event(%s, %s, %s)",
            (consumer_name, event_id, lease_token),
        ).fetchone()[0])

    @staticmethod
    def complete(
        connection: psycopg.Connection,
        event_id: UUID,
        lease_token: UUID,
    ) -> bool:
        return bool(connection.execute(
            "SELECT public.sima_complete_outbox_event(%s, %s)",
            (event_id, lease_token),
        ).fetchone()[0])

    @staticmethod
    def fail(
        connection: psycopg.Connection,
        event_id: UUID,
        lease_token: UUID,
        *,
        error_code: str,
        retry_delay_seconds: int,
    ) -> bool:
        return bool(connection.execute(
            "SELECT public.sima_fail_outbox_event(%s, %s, %s, %s)",
            (event_id, lease_token, error_code, retry_delay_seconds),
        ).fetchone()[0])
