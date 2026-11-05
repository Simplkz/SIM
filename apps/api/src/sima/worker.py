"""One-shot outbox dispatcher and handler contract.

The host may schedule :meth:`OutboxDispatcher.run_once` from a future worker
process. Handlers receive only the identifier-only event envelope and a worker
connection; each handler effect, inbox receipt, and completion are one database
transaction.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Protocol

import psycopg

from sima.outbox import ClaimedOutboxEvent, OutboxWorkerStore


ConnectionFactory = Callable[[], psycopg.Connection]


class OutboxEventHandler(Protocol):
    def __call__(
        self,
        connection: psycopg.Connection,
        event: ClaimedOutboxEvent,
    ) -> None: ...


class OutboxHandlerError(Exception):
    """Expected handler failure represented by a safe, non-sensitive code."""

    def __init__(self, error_code: str) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,63}", error_code):
            raise ValueError("invalid safe handler error code")
        self.error_code = error_code
        super().__init__(error_code)


@dataclass(frozen=True, slots=True)
class DispatchBatchResult:
    claimed: int
    completed: int
    deduplicated: int
    failed: int
    lease_lost: int


class OutboxDispatcher:
    """Claim work and atomically run a registered handler with inbox/completion.

    Handler registrations use the exact (event_type, event_version) pair;
    unknown versions fail closed instead of being sent to an older handler.
    The claim transaction commits before handler execution, so a process crash
    leaves a lease that can expire and be reclaimed. For each claimed event,
    the handler's domain writes, inbox insert, and outbox completion share one
    transaction. Exceptions roll that transaction back; only a stable error
    code is recorded in a separate transaction.
    """

    def __init__(
        self,
        handlers: Mapping[tuple[str, int], OutboxEventHandler],
        *,
        consumer_name: str,
        retry_delay_seconds: int = 30,
    ) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,63}", consumer_name):
            raise ValueError("invalid outbox consumer name")
        if not 0 <= retry_delay_seconds <= 86_400:
            raise ValueError("invalid outbox retry delay")
        self._handlers = dict(handlers)
        self._consumer_name = consumer_name
        self._retry_delay_seconds = retry_delay_seconds

    def run_once(
        self,
        connection_factory: ConnectionFactory,
        *,
        limit: int = 10,
        lease_seconds: int = 60,
    ) -> DispatchBatchResult:
        """Process one bounded batch; returns counters without event payloads."""
        with connection_factory() as claim_connection:
            events = OutboxWorkerStore.claim(
                claim_connection, limit=limit, lease_seconds=lease_seconds
            )

        completed = 0
        deduplicated = 0
        failed = 0
        lease_lost = 0
        for event in events:
            try:
                with connection_factory() as connection:
                    is_first_delivery = OutboxWorkerStore.record_inbox(
                        connection,
                        self._consumer_name,
                        event.id,
                        event.lease_token,
                    )
                    if is_first_delivery:
                        handler = self._handlers.get((event.event_type, event.event_version))
                        if handler is None:
                            raise OutboxHandlerError("handler_not_registered")
                        handler(connection, event)
                    if not OutboxWorkerStore.complete(
                        connection, event.id, event.lease_token
                    ):
                        raise OutboxHandlerError("lease_lost")
                completed += 1
                if not is_first_delivery:
                    deduplicated += 1
            except Exception as error:
                error_code = (
                    error.error_code
                    if isinstance(error, OutboxHandlerError)
                    else "handler_failed"
                )
                with connection_factory() as failure_connection:
                    failure_recorded = OutboxWorkerStore.fail(
                        failure_connection,
                        event.id,
                        event.lease_token,
                        error_code=error_code,
                        retry_delay_seconds=self._retry_delay_seconds,
                    )
                if failure_recorded:
                    failed += 1
                else:
                    lease_lost += 1

        return DispatchBatchResult(
            claimed=len(events),
            completed=completed,
            deduplicated=deduplicated,
            failed=failed,
            lease_lost=lease_lost,
        )
