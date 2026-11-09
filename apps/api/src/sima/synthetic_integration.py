"""Synthetic-only ERP integration core.

This module consumes only the local simulator. It performs no network I/O,
database access, persistence, provider discovery, or 1C-specific object mapping.
"""
from __future__ import annotations

import copy
import json
import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from importlib.resources import files
from threading import RLock
from typing import Any, Literal
from uuid import NAMESPACE_URL, uuid5

from sima.erp_contracts import (
    ContractContext,
    ContractError,
    NormalizedRecord,
    normalize_erp_record,
)


SyncMode = Literal["full", "delta"]
SyncStatus = Literal["success", "failed"]
OBJECT_TYPES = frozenset(
    {"product", "warehouse", "inventory_balance", "sale_line", "return_line"}
)


class IntegrationError(ValueError):
    """Content-free synthetic sync error with a stable safe code."""

    def __init__(self, code: str, *, attempts: int = 0) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,63}", code):
            raise ValueError("invalid integration error code")
        self.code = code
        self.attempts = attempts
        self.retry_attempts = max(0, attempts - 1)
        super().__init__(code)


class SimulatorTransientError(ValueError):
    """A synthetic transient failure; it never contains a response body."""

    def __init__(self) -> None:
        super().__init__("simulator_transient_failure")


@dataclass(frozen=True, slots=True)
class SyntheticResponsePage:
    mode: SyncMode
    cursor_in: str | None
    next_cursor: str | None
    has_more: bool
    records: tuple[Mapping[str, Any], ...]
    snapshot_id: str | None = None
    snapshot_complete: bool = False
    checkpoint_after: str | None = None
    covered_object_types: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    row_index: int
    code: str


@dataclass(frozen=True, slots=True)
class MappingResult:
    records: tuple[NormalizedRecord, ...]
    issues: tuple[ValidationIssue, ...]


@dataclass(frozen=True, slots=True)
class SyncCheckpoint:
    full_snapshot_id: str | None = None
    delta_cursor: str | None = None
    updated_at: str | None = None


@dataclass(frozen=True, slots=True)
class SyncRunSummary:
    run_id: str
    mode: SyncMode
    status: SyncStatus
    fetched_records: int
    normalized_records: int
    inserted_records: int
    duplicate_records: int
    rejected_records: int
    retry_attempts: int
    checkpoint_advanced: bool
    reconciliation: Mapping[str, int | str]
    quality_counts: Mapping[str, int]
    source_freshness: str
    observed_at: str
    last_success_at: str | None
    error_code: str | None


def _now_iso(clock: Callable[[], datetime]) -> str:
    value = clock()
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("clock_must_be_timezone_aware")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _json_safe(value: Any) -> Any:
    if is_dataclass(value):
        return _json_safe(asdict(value))
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_safe(item) for item in value]
    return value


def record_to_payload(record: NormalizedRecord) -> dict[str, Any]:
    """Serialize validated canonical values without converting decimals to floats."""
    return _json_safe(record)


def load_synthetic_fixture() -> dict[str, Any]:
    resource = files("sima").joinpath("synthetic_m2_fixture.v1.json")
    data = json.loads(resource.read_text(encoding="utf-8"))
    if data.get("purpose") != "synthetic_only" or data.get("fixture_version") != "m2.synthetic.v1":
        raise IntegrationError("synthetic_fixture_invalid")
    return data


def build_demo_context(
    tenant_id: str,
    fixture: Mapping[str, Any] | None = None,
) -> ContractContext:
    """Build a tenant-bound context from explicit synthetic mappings."""
    if not isinstance(tenant_id, str) or not tenant_id.strip():
        raise IntegrationError("trusted_tenant_missing")
    source_fixture = dict(fixture) if fixture is not None else load_synthetic_fixture()
    mappings = source_fixture.get("mappings")
    if not isinstance(mappings, Mapping):
        raise IntegrationError("synthetic_fixture_invalid")

    def canonical_id(kind: str, source_ref: str) -> str:
        return str(uuid5(NAMESPACE_URL, f"sim-synthetic:{tenant_id}:{kind}:{source_ref}"))

    raw_entities = mappings.get("legal_entities", {})
    if not isinstance(raw_entities, Mapping):
        raise IntegrationError("synthetic_fixture_invalid")
    entities = {
        str(source_ref): canonical_id("legal-entity", str(source_ref))
        for source_ref in raw_entities
    }
    try:
        product_scopes = {
            str(source_ref): frozenset(entities[str(entity_ref)] for entity_ref in refs)
            for source_ref, refs in mappings.get("product_entity_scopes", {}).items()
        }
        warehouse_scopes = {
            str(source_ref): frozenset(entities[str(entity_ref)] for entity_ref in refs)
            for source_ref, refs in mappings.get("warehouse_entity_scopes", {}).items()
        }
        sale_scopes = {
            str(source_ref): entities[str(entity_ref)]
            for source_ref, entity_ref in mappings.get("sale_entity_scopes", {}).items()
        }
    except (KeyError, TypeError):
        raise IntegrationError("synthetic_fixture_invalid") from None
    units = mappings.get("units", {})
    status_mappings = mappings.get("status_mappings", {})
    if not all(isinstance(value, Mapping) for value in (units, status_mappings)):
        raise IntegrationError("synthetic_fixture_invalid")
    instance_id = canonical_id("source-instance", "simulator")
    return ContractContext(
        tenant_id=tenant_id,
        source_instance_id=instance_id,
        legal_entities=entities,
        product_entity_scopes=product_scopes,
        warehouse_entity_scopes=warehouse_scopes,
        sale_entity_scopes=sale_scopes,
        units={str(key): str(value) for key, value in units.items()},
        status_mappings={
            str(object_type): {
                str(source_status): str(canonical_status)
                for source_status, canonical_status in status_map.items()
            }
            for object_type, status_map in status_mappings.items()
        },
    )


class SyntheticResponseSimulator:
    """Local deterministic response source; no HTTP client or 1C object names."""

    def __init__(
        self,
        pages: Mapping[SyncMode, Sequence[SyntheticResponsePage]],
        *,
        transient_failures: Mapping[tuple[SyncMode, str | None], int] | None = None,
        source_profile: Mapping[str, str] | None = None,
    ) -> None:
        self._pages = {mode: tuple(values) for mode, values in pages.items()}
        self._failures = dict(transient_failures or {})
        if any(not isinstance(count, int) or count < 0 for count in self._failures.values()):
            raise ValueError("invalid_synthetic_failure_plan")
        self.source_profile = dict(
            source_profile
            or {
                "source_kind": "local_synthetic_simulator",
                "configuration_version": "Unknown",
                "platform_build": "Unknown",
                "interface": "Unknown",
                "published_object_names": "Unknown",
            }
        )

    @classmethod
    def from_fixture(
        cls,
        fixture: Mapping[str, Any] | None = None,
        *,
        transient_failures: Mapping[tuple[SyncMode, str | None], int] | None = None,
    ) -> SyntheticResponseSimulator:
        data = dict(fixture) if fixture is not None else load_synthetic_fixture()
        if data.get("purpose") != "synthetic_only":
            raise IntegrationError("synthetic_fixture_invalid")
        pages: dict[SyncMode, tuple[SyntheticResponsePage, ...]] = {}
        for mode, key in (("full", "full_pages"), ("delta", "delta_pages")):
            raw_pages = data.get(key)
            if not isinstance(raw_pages, list):
                raise IntegrationError("synthetic_fixture_invalid")
            parsed: list[SyntheticResponsePage] = []
            for raw in raw_pages:
                if not isinstance(raw, Mapping) or raw.get("mode") != mode:
                    raise IntegrationError("synthetic_fixture_invalid")
                raw_records = raw.get("records")
                if not isinstance(raw_records, list) or not all(
                    isinstance(record, Mapping) for record in raw_records
                ):
                    raise IntegrationError("synthetic_fixture_invalid")
                parsed.append(
                    SyntheticResponsePage(
                        mode=mode,  # type: ignore[arg-type]
                        cursor_in=raw.get("cursor_in"),
                        next_cursor=raw.get("next_cursor"),
                        has_more=bool(raw.get("has_more")),
                        records=tuple(copy.deepcopy(raw_records)),
                        snapshot_id=raw.get("snapshot_id"),
                        snapshot_complete=bool(raw.get("snapshot_complete")),
                        checkpoint_after=raw.get("checkpoint_after"),
                        covered_object_types=tuple(raw.get("covered_object_types", ())),
                    )
                )
            pages[mode] = tuple(parsed)  # type: ignore[index]
        profile = data.get("source_profile")
        if not isinstance(profile, Mapping):
            raise IntegrationError("synthetic_fixture_invalid")
        return cls(pages, transient_failures=transient_failures, source_profile=profile)

    def fetch_page(self, mode: SyncMode, cursor: str | None) -> SyntheticResponsePage:
        failure_key = (mode, cursor)
        remaining = self._failures.get(failure_key, 0)
        if remaining:
            self._failures[failure_key] = remaining - 1
            raise SimulatorTransientError()
        matches = [
            page for page in self._pages.get(mode, ()) if page.cursor_in == cursor
        ]
        if len(matches) != 1:
            raise IntegrationError("simulator_page_unavailable")
        return copy.deepcopy(matches[0])


class MappingEngine:
    """Maps source-neutral synthetic response rows through the approved M1 contract."""

    def __init__(self, context: ContractContext) -> None:
        self._context = context

    def map_records(self, payloads: Sequence[Mapping[str, Any]]) -> MappingResult:
        normalized: list[NormalizedRecord] = []
        issues: list[ValidationIssue] = []
        for index, payload in enumerate(payloads):
            try:
                normalized.append(normalize_erp_record(payload, self._context))
            except ContractError as error:
                issues.append(ValidationIssue(index, error.code))
        return MappingResult(tuple(normalized), tuple(issues))


class ValidationEngine:
    """Enforces sync-specific invariants after M1 normalization."""

    def validate(self, record: NormalizedRecord, context: ContractContext) -> str | None:
        if record.tenant_id != context.tenant_id:
            return "tenant_context_mismatch"
        if record.source_instance_id != context.source_instance_id:
            return "source_context_mismatch"
        if record.object_type not in OBJECT_TYPES:
            return "object_type_invalid"
        if (
            not record.source_record_id
            or not isinstance(record.source_revision, str)
            or not record.source_revision.strip()
            or record.idempotency_key is None
        ):
            return "source_revision_required_for_sync"
        if not re.fullmatch(r"[0-9a-f]{64}", record.payload_sha256):
            return "normalized_digest_invalid"
        if record.revision_ordering != "unresolved" or record.freshness != "unknown":
            return "unapproved_version_semantics"
        return None


class SyntheticSyncEngine:
    """In-memory full/delta sync over the local simulator, never a runtime adapter."""

    def __init__(
        self,
        context: ContractContext,
        simulator: SyntheticResponseSimulator,
        *,
        max_attempts: int = 3,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if not 1 <= max_attempts <= 5:
            raise ValueError("max_attempts_out_of_range")
        self.context = context
        self.simulator = simulator
        self._mapper = MappingEngine(context)
        self._validator = ValidationEngine()
        self._max_attempts = max_attempts
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._records: dict[str, NormalizedRecord] = {}
        self._checkpoint = SyncCheckpoint()
        self._run_sequence = 0
        self._runs: list[SyncRunSummary] = []
        self._lock = RLock()
        self._last_success_at: str | None = None

    @property
    def checkpoint(self) -> SyncCheckpoint:
        return self._checkpoint

    def run_full(self) -> SyncRunSummary:
        with self._lock:
            return self._run_full_locked()

    def _run_full_locked(self) -> SyncRunSummary:
        started_at = _now_iso(self._clock)
        cursor: str | None = None
        seen_cursors: set[str] = set()
        staged: dict[str, NormalizedRecord] = {}
        snapshot_identities_seen: set[tuple[str, str]] = set()
        attempts = fetched = normalized_count = duplicate_count = rejected_count = 0
        quality = Counter()
        snapshot_id: str | None = None
        covered_types: frozenset[str] | None = None
        checkpoint_after: str | None = None
        failure_code: str | None = None
        try:
            while True:
                page, page_retries = self._fetch_with_retry("full", cursor)
                attempts += page_retries
                self._assert_page(page, "full", cursor)
                if not page.snapshot_id:
                    raise IntegrationError("snapshot_identity_missing")
                if snapshot_id is None:
                    snapshot_id = page.snapshot_id
                elif snapshot_id != page.snapshot_id:
                    raise IntegrationError("snapshot_identity_changed")
                page_types = frozenset(page.covered_object_types)
                if not page_types or not page_types.issubset(OBJECT_TYPES):
                    raise IntegrationError("snapshot_scope_invalid")
                if covered_types is None:
                    covered_types = page_types
                elif covered_types != page_types:
                    raise IntegrationError("snapshot_scope_changed")
                mapped = self._mapper.map_records(page.records)
                fetched += len(page.records)
                if mapped.issues:
                    rejected_count += len(mapped.issues)
                    raise IntegrationError("record_validation_failed")
                normalized_count += len(mapped.records)
                for record in mapped.records:
                    validation_code = self._validator.validate(record, self.context)
                    if validation_code is not None:
                        rejected_count += 1
                        raise IntegrationError(validation_code)
                    if record.object_type not in page_types:
                        rejected_count += 1
                        raise IntegrationError("snapshot_record_outside_scope")
                    quality.update(record.quality_flags)
                    snapshot_identities_seen.add((record.object_type, record.source_record_id))
                    if self._stage_record(staged, record):
                        duplicate_count += 1
                if page.has_more:
                    next_cursor = page.next_cursor
                    if (
                        not isinstance(next_cursor, str)
                        or not next_cursor
                        or next_cursor == cursor
                        or next_cursor in seen_cursors
                    ):
                        raise IntegrationError("page_cursor_invalid")
                    if cursor is not None:
                        seen_cursors.add(cursor)
                    cursor = next_cursor
                    continue
                if not page.snapshot_complete:
                    raise IntegrationError("snapshot_incomplete")
                if not isinstance(page.checkpoint_after, str) or not page.checkpoint_after:
                    raise IntegrationError("snapshot_checkpoint_missing")
                checkpoint_after = page.checkpoint_after
                break

            assert snapshot_id is not None and covered_types is not None and checkpoint_after is not None
            self._check_store_conflicts(staged)
            prior_identities = {
                (record.object_type, record.source_record_id)
                for record in self._records.values()
                if record.object_type in covered_types
            }
            missing = len(prior_identities - snapshot_identities_seen)
            inserted = len(staged)
            self._records.update(staged)
            observed_at = _now_iso(self._clock)
            same_snapshot_replay = self._checkpoint.full_snapshot_id == snapshot_id
            committed_delta_cursor = (
                self._checkpoint.delta_cursor
                if same_snapshot_replay and self._checkpoint.delta_cursor is not None
                else checkpoint_after
            )
            advanced = (
                self._checkpoint.full_snapshot_id != snapshot_id
                or self._checkpoint.delta_cursor != committed_delta_cursor
            )
            self._checkpoint = SyncCheckpoint(
                full_snapshot_id=snapshot_id,
                delta_cursor=committed_delta_cursor,
                updated_at=observed_at,
            )
            self._last_success_at = observed_at
            reconciliation: dict[str, int | str] = {
                "status": "attention" if missing else "matched",
                "source_identities_missing_from_snapshot": missing,
                "records_removed": 0,
            }
            return self._finish(
                "full", "success", started_at, observed_at, fetched, normalized_count,
                inserted, duplicate_count, rejected_count, attempts, advanced,
                reconciliation, quality, None,
            )
        except IntegrationError as error:
            failure_code = error.code
            attempts += error.retry_attempts
        except ContractError as error:
            failure_code = error.code
        observed_at = _now_iso(self._clock)
        return self._finish(
            "full", "failed", started_at, observed_at, fetched, normalized_count,
            0, duplicate_count, rejected_count, attempts, False,
            {"status": "not_run", "source_identities_missing_from_snapshot": 0, "records_removed": 0},
            quality, failure_code or "sync_failed",
        )

    def run_delta(self) -> SyncRunSummary:
        with self._lock:
            return self._run_delta_locked()

    def _run_delta_locked(self) -> SyncRunSummary:
        started_at = _now_iso(self._clock)
        original_cursor = self._checkpoint.delta_cursor
        cursor = original_cursor
        staged: dict[str, NormalizedRecord] = {}
        attempts = fetched = normalized_count = duplicate_count = rejected_count = 0
        quality = Counter()
        seen_cursors: set[str] = set()
        failure_code: str | None = None
        try:
            if cursor is None:
                raise IntegrationError("full_sync_required")
            while True:
                page, page_retries = self._fetch_with_retry("delta", cursor)
                attempts += page_retries
                self._assert_page(page, "delta", cursor)
                mapped = self._mapper.map_records(page.records)
                fetched += len(page.records)
                if mapped.issues:
                    rejected_count += len(mapped.issues)
                    raise IntegrationError("record_validation_failed")
                normalized_count += len(mapped.records)
                for record in mapped.records:
                    validation_code = self._validator.validate(record, self.context)
                    if validation_code is not None:
                        rejected_count += 1
                        raise IntegrationError(validation_code)
                    quality.update(record.quality_flags)
                    if self._stage_record(staged, record):
                        duplicate_count += 1
                next_cursor = page.next_cursor
                if not isinstance(next_cursor, str) or not next_cursor:
                    raise IntegrationError("delta_checkpoint_missing")
                if page.has_more:
                    if next_cursor == cursor or next_cursor in seen_cursors:
                        raise IntegrationError("page_cursor_invalid")
                    seen_cursors.add(cursor)
                    cursor = next_cursor
                    continue
                cursor = next_cursor
                break

            self._check_store_conflicts(staged)
            inserted = len(staged)
            self._records.update(staged)
            observed_at = _now_iso(self._clock)
            advanced = cursor != original_cursor
            self._checkpoint = SyncCheckpoint(
                full_snapshot_id=self._checkpoint.full_snapshot_id,
                delta_cursor=cursor,
                updated_at=observed_at,
            )
            self._last_success_at = observed_at
            return self._finish(
                "delta", "success", started_at, observed_at, fetched, normalized_count,
                inserted, duplicate_count, rejected_count, attempts, advanced,
                {"status": "not_applicable", "source_identities_missing_from_snapshot": 0, "records_removed": 0},
                quality, None,
            )
        except IntegrationError as error:
            failure_code = error.code
            attempts += error.retry_attempts
        except ContractError as error:
            failure_code = error.code
        observed_at = _now_iso(self._clock)
        return self._finish(
            "delta", "failed", started_at, observed_at, fetched, normalized_count,
            0, duplicate_count, rejected_count, attempts, False,
            {"status": "not_applicable", "source_identities_missing_from_snapshot": 0, "records_removed": 0},
            quality, failure_code or "sync_failed",
        )

    def _fetch_with_retry(
        self, mode: SyncMode, cursor: str | None
    ) -> tuple[SyntheticResponsePage, int]:
        for attempt in range(1, self._max_attempts + 1):
            try:
                return self.simulator.fetch_page(mode, cursor), attempt - 1
            except SimulatorTransientError:
                if attempt == self._max_attempts:
                    raise IntegrationError("simulator_unavailable", attempts=attempt) from None
        raise IntegrationError("simulator_unavailable", attempts=self._max_attempts)

    @staticmethod
    def _assert_page(
        page: SyntheticResponsePage,
        expected_mode: SyncMode,
        expected_cursor: str | None,
    ) -> None:
        if page.mode != expected_mode:
            raise IntegrationError("page_mode_mismatch")
        if page.cursor_in != expected_cursor:
            raise IntegrationError("page_cursor_mismatch")

    def _stage_record(
        self, staged: dict[str, NormalizedRecord], record: NormalizedRecord
    ) -> bool:
        key = record.idempotency_key
        if key is None:
            raise IntegrationError("source_revision_required_for_sync")
        current = staged.get(key) or self._records.get(key)
        if current is not None:
            if current.payload_sha256 != record.payload_sha256:
                raise IntegrationError("idempotency_conflict")
            return True
        staged[key] = record
        return False

    def _check_store_conflicts(self, staged: Mapping[str, NormalizedRecord]) -> None:
        for key, record in staged.items():
            current = self._records.get(key)
            if current is not None and current.payload_sha256 != record.payload_sha256:
                raise IntegrationError("idempotency_conflict")

    def _finish(
        self,
        mode: SyncMode,
        status: SyncStatus,
        started_at: str,
        observed_at: str,
        fetched: int,
        normalized: int,
        inserted: int,
        duplicates: int,
        rejected: int,
        attempts: int,
        checkpoint_advanced: bool,
        reconciliation: Mapping[str, int | str],
        quality: Mapping[str, int],
        error_code: str | None,
    ) -> SyncRunSummary:
        self._run_sequence += 1
        if status == "success":
            last_success = observed_at
        else:
            last_success = self._last_success_at
        summary = SyncRunSummary(
            run_id=f"synthetic-run-{self._run_sequence:06d}",
            mode=mode,
            status=status,
            fetched_records=fetched,
            normalized_records=normalized,
            inserted_records=inserted,
            duplicate_records=duplicates,
            rejected_records=rejected,
            retry_attempts=max(0, attempts),
            checkpoint_advanced=checkpoint_advanced,
            reconciliation=dict(reconciliation),
            quality_counts=dict(sorted(quality.items())),
            source_freshness="unknown",
            observed_at=observed_at,
            last_success_at=last_success,
            error_code=error_code,
        )
        self._runs.append(summary)
        return summary

    def dashboard(self) -> dict[str, Any]:
        with self._lock:
            records = sorted(
                self._records.values(),
                key=lambda record: (record.object_type, record.source_record_id, record.payload_sha256),
            )
            type_counts = Counter(record.object_type for record in records)
            quality_counts = Counter(
                flag for record in records for flag in record.quality_flags
            )
            return {
                "tenant_id": self.context.tenant_id,
                "source_instance_id": self.context.source_instance_id,
                "validation_state": "contract_validated",
                "source_profile": dict(self.simulator.source_profile),
                "sync_checkpoint": {
                    "full_snapshot_id": self._checkpoint.full_snapshot_id,
                    "delta_cursor_available": self._checkpoint.delta_cursor is not None,
                    "updated_at": self._checkpoint.updated_at,
                },
                "monitoring": {
                    "record_versions": len(records),
                    "counts_by_object_type": dict(sorted(type_counts.items())),
                    "quality_counts": dict(sorted(quality_counts.items())),
                    "source_freshness": "unknown",
                    "last_success_at": self._last_success_at,
                    "runs": [_json_safe(run) for run in self._runs[-20:]],
                },
                "records": [record_to_payload(record) for record in records],
                "deletion_policy": "absent_from_snapshot_never_deletes",
            }


class SyntheticIntegrationRegistry:
    """Keeps independent ephemeral simulator state for each authenticated tenant."""

    def __init__(
        self,
        *,
        fixture: Mapping[str, Any] | None = None,
        simulator_factory: Callable[[], SyntheticResponseSimulator] | None = None,
    ) -> None:
        self._fixture = copy.deepcopy(dict(fixture)) if fixture is not None else load_synthetic_fixture()
        self._simulator_factory = simulator_factory or (
            lambda: SyntheticResponseSimulator.from_fixture(self._fixture)
        )
        self._engines: dict[str, SyntheticSyncEngine] = {}
        self._lock = RLock()

    def engine_for(self, tenant_id: str) -> SyntheticSyncEngine:
        with self._lock:
            engine = self._engines.get(tenant_id)
            if engine is None:
                context = build_demo_context(tenant_id, self._fixture)
                engine = SyntheticSyncEngine(context, self._simulator_factory())
                self._engines[tenant_id] = engine
            return engine
