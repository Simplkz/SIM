"""Add append-only audit events and a transactional outbox."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0004_audit_outbox"
down_revision = "0003_tenant_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("event_key", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("request_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("legal_entity_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("subject_type", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint(
            "event_type ~ '^[a-z][a-z0-9_]{0,31}([.][a-z][a-z0-9_]{0,31}){1,3}$'",
            name="ck_audit_events_type_format",
        ),
        sa.CheckConstraint(
            "subject_type ~ '^[a-z][a-z0-9_]{0,63}$'",
            name="ck_audit_events_subject_type_format",
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_audit_events_tenant_id"),
        sa.UniqueConstraint("tenant_id", "event_key", name="uq_audit_events_tenant_event_key"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT",
                                name="fk_audit_events_tenant"),
    )
    op.create_index("ix_audit_events_tenant_created",
                    "audit_events", ["tenant_id", "created_at", "id"])
    op.create_index("ix_audit_events_request", "audit_events", ["tenant_id", "request_id"])

    op.create_table(
        "outbox_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("audit_event_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("request_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("event_version", sa.SmallInteger(), nullable=False,
                  server_default=sa.text("1")),
        sa.Column("subject_type", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("attempt_count", sa.SmallInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("max_attempts", sa.SmallInteger(), nullable=False, server_default=sa.text("5")),
        sa.Column("progress_percent", sa.SmallInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("lease_token", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error_code", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dead_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("event_version > 0", name="ck_outbox_events_version_positive"),
        sa.CheckConstraint("attempt_count BETWEEN 0 AND max_attempts AND max_attempts BETWEEN 1 AND 5",
                           name="ck_outbox_events_attempts"),
        sa.CheckConstraint("progress_percent BETWEEN 0 AND 100",
                           name="ck_outbox_events_progress"),
        sa.CheckConstraint("status IN ('pending', 'processing', 'delivered', 'dead')",
                           name="ck_outbox_events_status"),
        sa.CheckConstraint(
            "(status = 'processing' AND lease_token IS NOT NULL AND lease_expires_at IS NOT NULL) "
            "OR (status <> 'processing' AND lease_token IS NULL AND lease_expires_at IS NULL)",
            name="ck_outbox_events_lease_state",
        ),
        sa.CheckConstraint(
            "last_error_code IS NULL OR last_error_code ~ '^[a-z][a-z0-9_.-]{0,63}$'",
            name="ck_outbox_events_safe_error_code",
        ),
        sa.CheckConstraint(
            "(status = 'delivered' AND delivered_at IS NOT NULL) OR "
            "(status <> 'delivered' AND delivered_at IS NULL)",
            name="ck_outbox_events_delivered_state",
        ),
        sa.CheckConstraint(
            "(status = 'dead' AND dead_at IS NOT NULL) OR (status <> 'dead' AND dead_at IS NULL)",
            name="ck_outbox_events_dead_state",
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_outbox_events_tenant_id"),
        sa.UniqueConstraint("tenant_id", "audit_event_id", name="uq_outbox_events_audit"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT",
                                name="fk_outbox_events_tenant"),
        sa.ForeignKeyConstraint(["tenant_id", "audit_event_id"],
                                ["audit_events.tenant_id", "audit_events.id"],
                                ondelete="RESTRICT", name="fk_outbox_events_audit"),
    )
    op.create_index(
        "ix_outbox_events_ready",
        "outbox_events",
        ["available_at", "created_at", "id"],
        postgresql_where=sa.text("status IN ('pending', 'processing')"),
    )

    op.create_table(
        "inbox_events",
        sa.Column("consumer_name", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("outbox_event_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint(
            "consumer_name ~ '^[a-z][a-z0-9_.-]{0,63}$'",
            name="ck_inbox_events_consumer_format",
        ),
        sa.PrimaryKeyConstraint("consumer_name", "outbox_event_id",
                                name="pk_inbox_events_consumer_event"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT",
                                name="fk_inbox_events_tenant"),
        sa.ForeignKeyConstraint(["tenant_id", "outbox_event_id"],
                                ["outbox_events.tenant_id", "outbox_events.id"],
                                ondelete="RESTRICT", name="fk_inbox_events_outbox"),
    )

    op.execute(
        """
        CREATE FUNCTION public.sima_reject_audit_event_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            RAISE EXCEPTION 'audit events are append-only'
                USING ERRCODE = '55000';
        END
        $function$;
        CREATE TRIGGER audit_events_append_only
            BEFORE UPDATE OR DELETE ON public.audit_events
            FOR EACH ROW EXECUTE FUNCTION public.sima_reject_audit_event_mutation();

        ALTER TABLE public.audit_events ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.audit_events FORCE ROW LEVEL SECURITY;
        ALTER TABLE public.outbox_events ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.outbox_events FORCE ROW LEVEL SECURITY;
        ALTER TABLE public.inbox_events ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.inbox_events FORCE ROW LEVEL SECURITY;

        CREATE POLICY audit_events_read_member ON public.audit_events
            FOR SELECT TO sima_app
            USING (
                tenant_id = NULLIF(current_setting('sima.tenant_id', true), '')::uuid
                AND EXISTS (
                    SELECT 1 FROM public.memberships AS membership
                    WHERE membership.tenant_id = audit_events.tenant_id
                      AND membership.user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid
                )
                AND (
                    legal_entity_id IS NULL
                    OR EXISTS (
                        SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                        WHERE scope.tenant_id = audit_events.tenant_id
                          AND scope.user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid
                          AND scope.legal_entity_id = audit_events.legal_entity_id
                    )
                )
            );
        CREATE POLICY audit_events_migrator_all ON public.audit_events TO sima_migrator
            USING (true) WITH CHECK (true);
        CREATE POLICY outbox_events_migrator_all ON public.outbox_events TO sima_migrator
            USING (true) WITH CHECK (true);
        CREATE POLICY inbox_events_migrator_all ON public.inbox_events TO sima_migrator
            USING (true) WITH CHECK (true);

        CREATE FUNCTION public.sima_record_audit_outbox(
            p_event_key uuid,
            p_request_id uuid,
            p_event_type text,
            p_subject_type text,
            p_subject_id uuid,
            p_legal_entity_id uuid DEFAULT NULL
        )
        RETURNS TABLE(audit_id uuid, outbox_id uuid, was_created boolean)
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE
            v_tenant_id uuid;
            v_actor_user_id uuid;
            v_audit_id uuid;
            v_outbox_id uuid;
        BEGIN
            v_tenant_id := NULLIF(current_setting('sima.tenant_id', true), '')::uuid;
            v_actor_user_id := NULLIF(current_setting('sima.user_id', true), '')::uuid;
            IF v_tenant_id IS NULL OR v_actor_user_id IS NULL
               OR p_event_key IS NULL OR p_request_id IS NULL
               OR p_subject_id IS NULL
               OR p_event_type IS NULL
               OR p_event_type !~ '^[a-z][a-z0-9_]{0,31}([.][a-z][a-z0-9_]{0,31}){1,3}$'
               OR p_subject_type IS NULL
               OR p_subject_type !~ '^[a-z][a-z0-9_]{0,63}$' THEN
                RAISE EXCEPTION 'invalid audit event parameters' USING ERRCODE = '22023';
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM public.memberships AS membership
                WHERE membership.tenant_id = v_tenant_id
                  AND membership.user_id = v_actor_user_id
            ) THEN
                RAISE EXCEPTION 'tenant membership required' USING ERRCODE = '42501';
            END IF;
            IF p_legal_entity_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                WHERE scope.tenant_id = v_tenant_id
                  AND scope.user_id = v_actor_user_id
                  AND scope.legal_entity_id = p_legal_entity_id
            ) THEN
                RAISE EXCEPTION 'legal entity scope required' USING ERRCODE = '42501';
            END IF;

            INSERT INTO public.audit_events (
                tenant_id, event_key, request_id, actor_user_id, legal_entity_id,
                event_type, subject_type, subject_id
            )
            VALUES (
                v_tenant_id, p_event_key, p_request_id, v_actor_user_id, p_legal_entity_id,
                p_event_type, p_subject_type, p_subject_id
            )
            ON CONFLICT (tenant_id, event_key) DO NOTHING
            RETURNING id INTO v_audit_id;

            IF v_audit_id IS NULL THEN
                SELECT event.id, outbox.id
                INTO v_audit_id, v_outbox_id
                FROM public.audit_events AS event
                JOIN public.outbox_events AS outbox
                  ON outbox.tenant_id = event.tenant_id AND outbox.audit_event_id = event.id
                WHERE event.tenant_id = v_tenant_id AND event.event_key = p_event_key;
                IF v_audit_id IS NULL THEN
                    RAISE EXCEPTION 'audit idempotency record is inconsistent'
                        USING ERRCODE = '40001';
                END IF;
                IF EXISTS (
                    SELECT 1 FROM public.audit_events AS event
                    WHERE event.tenant_id = v_tenant_id AND event.id = v_audit_id
                      AND (event.request_id <> p_request_id
                           OR event.actor_user_id <> v_actor_user_id
                           OR event.legal_entity_id IS DISTINCT FROM p_legal_entity_id
                           OR event.event_type <> p_event_type
                           OR event.subject_type <> p_subject_type
                           OR event.subject_id <> p_subject_id)
                ) THEN
                    RAISE EXCEPTION 'idempotency key was already used for another event'
                        USING ERRCODE = '22023';
                END IF;
                RETURN QUERY SELECT v_audit_id, v_outbox_id, false;
                RETURN;
            END IF;

            INSERT INTO public.outbox_events (
                tenant_id, audit_event_id, request_id, event_type, subject_type, subject_id
            )
            VALUES (
                v_tenant_id, v_audit_id, p_request_id, p_event_type, p_subject_type, p_subject_id
            )
            RETURNING id INTO v_outbox_id;
            RETURN QUERY SELECT v_audit_id, v_outbox_id, true;
        END
        $function$;

        CREATE FUNCTION public.sima_claim_outbox_events(
            p_limit integer,
            p_lease_seconds integer
        )
        RETURNS TABLE(
            outbox_event_id uuid,
            tenant_id uuid,
            audit_event_id uuid,
            request_id uuid,
            event_type text,
            event_version smallint,
            subject_type text,
            subject_id uuid,
            attempt_count smallint,
            lease_token uuid,
            progress_percent smallint
        )
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 50
               OR p_lease_seconds IS NULL OR p_lease_seconds NOT BETWEEN 5 AND 300 THEN
                RAISE EXCEPTION 'invalid outbox claim parameters' USING ERRCODE = '22023';
            END IF;
            UPDATE public.outbox_events AS expired
            SET status = 'dead', dead_at = now(),
                lease_token = NULL, lease_expires_at = NULL,
                last_error_code = 'lease_expired'
            WHERE expired.status = 'processing'
              AND expired.lease_expires_at <= now()
              AND expired.attempt_count >= expired.max_attempts;

            RETURN QUERY
            WITH due AS (
                SELECT event.id
                FROM public.outbox_events AS event
                WHERE (
                    (event.status = 'pending' AND event.available_at <= now())
                    OR (event.status = 'processing' AND event.lease_expires_at <= now()
                        AND event.attempt_count < event.max_attempts)
                )
                ORDER BY event.available_at, event.created_at, event.id
                LIMIT p_limit
                FOR UPDATE SKIP LOCKED
            ),
            claimed AS (
                UPDATE public.outbox_events AS event
                SET status = 'processing',
                    attempt_count = event.attempt_count + 1,
                    lease_token = gen_random_uuid(),
                    lease_expires_at = now() + make_interval(secs => p_lease_seconds),
                    last_error_code = NULL
                FROM due
                WHERE event.id = due.id
                RETURNING event.id, event.tenant_id, event.audit_event_id, event.request_id,
                          event.event_type, event.event_version, event.subject_type,
                          event.subject_id, event.attempt_count, event.lease_token,
                          event.progress_percent
            )
            SELECT claimed.id, claimed.tenant_id, claimed.audit_event_id, claimed.request_id,
                   claimed.event_type, claimed.event_version, claimed.subject_type,
                   claimed.subject_id, claimed.attempt_count, claimed.lease_token,
                   claimed.progress_percent
            FROM claimed;
        END
        $function$;

        CREATE FUNCTION public.sima_update_outbox_progress(
            p_event_id uuid, p_lease_token uuid, p_progress_percent integer
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            IF p_progress_percent IS NULL OR p_progress_percent NOT BETWEEN 0 AND 99 THEN
                RAISE EXCEPTION 'invalid outbox progress' USING ERRCODE = '22023';
            END IF;
            UPDATE public.outbox_events
            SET progress_percent = p_progress_percent
            WHERE id = p_event_id AND status = 'processing'
              AND lease_token = p_lease_token AND lease_expires_at > now();
            RETURN FOUND;
        END
        $function$;

        CREATE FUNCTION public.sima_record_inbox_event(
            p_consumer_name text, p_event_id uuid, p_lease_token uuid
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE v_tenant_id uuid;
        BEGIN
            IF p_consumer_name IS NULL OR p_consumer_name !~ '^[a-z][a-z0-9_.-]{0,63}$' THEN
                RAISE EXCEPTION 'invalid inbox consumer' USING ERRCODE = '22023';
            END IF;
            SELECT event.tenant_id INTO v_tenant_id
            FROM public.outbox_events AS event
            WHERE event.id = p_event_id AND event.status = 'processing'
              AND event.lease_token = p_lease_token AND event.lease_expires_at > now();
            IF v_tenant_id IS NULL THEN
                RETURN false;
            END IF;
            INSERT INTO public.inbox_events (consumer_name, tenant_id, outbox_event_id)
            VALUES (p_consumer_name, v_tenant_id, p_event_id)
            ON CONFLICT (consumer_name, outbox_event_id) DO NOTHING;
            RETURN FOUND;
        END
        $function$;

        CREATE FUNCTION public.sima_complete_outbox_event(
            p_event_id uuid, p_lease_token uuid
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            UPDATE public.outbox_events
            SET status = 'delivered', delivered_at = now(), progress_percent = 100,
                lease_token = NULL, lease_expires_at = NULL, last_error_code = NULL
            WHERE id = p_event_id AND status = 'processing'
              AND lease_token = p_lease_token AND lease_expires_at > now();
            RETURN FOUND;
        END
        $function$;

        CREATE FUNCTION public.sima_fail_outbox_event(
            p_event_id uuid, p_lease_token uuid, p_error_code text, p_retry_delay_seconds integer
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            IF p_error_code IS NULL OR p_error_code !~ '^[a-z][a-z0-9_.-]{0,63}$'
               OR p_retry_delay_seconds IS NULL OR p_retry_delay_seconds NOT BETWEEN 0 AND 86400 THEN
                RAISE EXCEPTION 'invalid outbox failure parameters' USING ERRCODE = '22023';
            END IF;
            UPDATE public.outbox_events
            SET status = CASE WHEN attempt_count >= max_attempts THEN 'dead' ELSE 'pending' END,
                available_at = CASE WHEN attempt_count >= max_attempts THEN available_at
                                    ELSE now() + make_interval(secs => p_retry_delay_seconds) END,
                dead_at = CASE WHEN attempt_count >= max_attempts THEN now() ELSE NULL END,
                lease_token = NULL, lease_expires_at = NULL,
                last_error_code = p_error_code
            WHERE id = p_event_id AND status = 'processing'
              AND lease_token = p_lease_token AND lease_expires_at > now();
            RETURN FOUND;
        END
        $function$;

        CREATE FUNCTION public.sima_retry_dead_outbox_event(p_event_id uuid)
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            UPDATE public.outbox_events
            SET status = 'pending', attempt_count = 0, progress_percent = 0,
                available_at = now(), dead_at = NULL, last_error_code = NULL
            WHERE id = p_event_id AND status = 'dead';
            RETURN FOUND;
        END
        $function$;

        REVOKE ALL ON FUNCTION public.sima_reject_audit_event_mutation() FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_record_audit_outbox(uuid, uuid, text, text, uuid, uuid)
            FROM PUBLIC, sima_worker;
        REVOKE ALL ON FUNCTION public.sima_claim_outbox_events(integer, integer)
            FROM PUBLIC, sima_app;
        REVOKE ALL ON FUNCTION public.sima_update_outbox_progress(uuid, uuid, integer)
            FROM PUBLIC, sima_app;
        REVOKE ALL ON FUNCTION public.sima_record_inbox_event(text, uuid, uuid)
            FROM PUBLIC, sima_app;
        REVOKE ALL ON FUNCTION public.sima_complete_outbox_event(uuid, uuid)
            FROM PUBLIC, sima_app;
        REVOKE ALL ON FUNCTION public.sima_fail_outbox_event(uuid, uuid, text, integer)
            FROM PUBLIC, sima_app;
        REVOKE ALL ON FUNCTION public.sima_retry_dead_outbox_event(uuid)
            FROM PUBLIC, sima_app, sima_worker;

        GRANT EXECUTE ON FUNCTION public.sima_record_audit_outbox(uuid, uuid, text, text, uuid, uuid)
            TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_claim_outbox_events(integer, integer),
            public.sima_update_outbox_progress(uuid, uuid, integer),
            public.sima_record_inbox_event(text, uuid, uuid),
            public.sima_complete_outbox_event(uuid, uuid),
            public.sima_fail_outbox_event(uuid, uuid, text, integer)
            TO sima_worker;
        GRANT EXECUTE ON FUNCTION public.sima_retry_dead_outbox_event(uuid)
            TO sima_migrator;

        GRANT SELECT ON public.audit_events TO sima_app;
        REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON public.audit_events FROM PUBLIC, sima_app, sima_worker;
        REVOKE ALL ON public.outbox_events, public.inbox_events
            FROM PUBLIC, sima_app, sima_worker;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP FUNCTION public.sima_retry_dead_outbox_event(uuid);
        DROP FUNCTION public.sima_fail_outbox_event(uuid, uuid, text, integer);
        DROP FUNCTION public.sima_complete_outbox_event(uuid, uuid);
        DROP FUNCTION public.sima_record_inbox_event(text, uuid, uuid);
        DROP FUNCTION public.sima_update_outbox_progress(uuid, uuid, integer);
        DROP FUNCTION public.sima_claim_outbox_events(integer, integer);
        DROP FUNCTION public.sima_record_audit_outbox(uuid, uuid, text, text, uuid, uuid);
        DROP POLICY inbox_events_migrator_all ON public.inbox_events;
        DROP POLICY outbox_events_migrator_all ON public.outbox_events;
        DROP POLICY audit_events_migrator_all ON public.audit_events;
        DROP POLICY audit_events_read_member ON public.audit_events;
        DROP TRIGGER audit_events_append_only ON public.audit_events;
        DROP FUNCTION public.sima_reject_audit_event_mutation();
        """
    )
    op.drop_table("inbox_events")
    op.drop_index("ix_outbox_events_ready", table_name="outbox_events")
    op.drop_table("outbox_events")
    op.drop_index("ix_audit_events_request", table_name="audit_events")
    op.drop_index("ix_audit_events_tenant_created", table_name="audit_events")
    op.drop_table("audit_events")
