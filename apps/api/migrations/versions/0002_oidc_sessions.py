"""Add OIDC identity mappings and revocable opaque app sessions."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0002_oidc_sessions"
down_revision = "0001_tenant_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_identities",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("issuer", sa.Text(), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("char_length(btrim(issuer)) BETWEEN 1 AND 2048",
                           name="ck_auth_identities_issuer_length"),
        sa.CheckConstraint("char_length(btrim(subject)) BETWEEN 1 AND 512",
                           name="ck_auth_identities_subject_length"),
        sa.UniqueConstraint("issuer", "subject", name="uq_auth_identities_issuer_subject"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE",
                                name="fk_auth_identities_user"),
    )
    op.create_index("ix_auth_identities_user_id", "auth_identities", ["user_id"])
    op.create_table(
        "app_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("session_hash", sa.LargeBinary(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("octet_length(session_hash) = 32",
                           name="ck_app_sessions_hash_length"),
        sa.UniqueConstraint("session_hash", name="uq_app_sessions_session_hash"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE",
                                name="fk_app_sessions_user"),
    )
    op.create_index("ix_app_sessions_user_expires", "app_sessions", ["user_id", "expires_at"])
    op.create_table(
        "oidc_login_challenges",
        sa.Column("challenge_hash", sa.LargeBinary(), primary_key=True, nullable=False),
        sa.Column("state_hash", sa.LargeBinary(), nullable=False),
        sa.Column("nonce_hash", sa.LargeBinary(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("octet_length(challenge_hash) = 32 AND octet_length(state_hash) = 32 AND octet_length(nonce_hash) = 32",
                           name="ck_oidc_login_challenges_hash_length"),
    )
    op.create_table(
        "oidc_token_exchanges",
        sa.Column("token_hash", sa.LargeBinary(), primary_key=True, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("octet_length(token_hash) = 32",
                           name="ck_oidc_token_exchanges_hash_length"),
    )

    op.execute(
        """
        CREATE FUNCTION public.sima_create_oidc_challenge(
            p_challenge_hash bytea, p_state_hash bytea, p_nonce_hash bytea, p_expires_at timestamptz
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            DELETE FROM public.oidc_login_challenges
            WHERE expires_at < now() - interval '1 day' OR consumed_at < now() - interval '1 day';
            IF p_challenge_hash IS NULL OR octet_length(p_challenge_hash) <> 32
               OR p_state_hash IS NULL OR octet_length(p_state_hash) <> 32
               OR p_nonce_hash IS NULL OR octet_length(p_nonce_hash) <> 32
               OR p_expires_at <= now()
               OR p_expires_at > now() + interval '5 minutes' THEN
                RETURN false;
            END IF;
            INSERT INTO public.oidc_login_challenges
                (challenge_hash, state_hash, nonce_hash, expires_at)
            VALUES (p_challenge_hash, p_state_hash, p_nonce_hash, p_expires_at);
            RETURN true;
        END
        $function$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.sima_consume_oidc_challenge(
            p_challenge_hash bytea, p_state_hash bytea, p_nonce_hash bytea
        )
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            UPDATE public.oidc_login_challenges
            SET consumed_at = now()
            WHERE challenge_hash = p_challenge_hash
              AND state_hash = p_state_hash
              AND nonce_hash = p_nonce_hash
              AND consumed_at IS NULL
              AND expires_at > now();
            RETURN FOUND;
        END
        $function$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.sima_resolve_or_create_identity(p_issuer text, p_subject text)
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE v_user_id uuid;
        BEGIN
            IF p_issuer IS NULL OR char_length(btrim(p_issuer)) NOT BETWEEN 1 AND 2048
               OR p_subject IS NULL OR char_length(btrim(p_subject)) NOT BETWEEN 1 AND 512 THEN
                RAISE EXCEPTION 'invalid identity key' USING ERRCODE = '22023';
            END IF;
            BEGIN
                INSERT INTO public.users DEFAULT VALUES RETURNING id INTO v_user_id;
                INSERT INTO public.auth_identities (user_id, issuer, subject)
                VALUES (v_user_id, p_issuer, p_subject);
                RETURN v_user_id;
            EXCEPTION WHEN unique_violation THEN
                SELECT identity.user_id INTO v_user_id
                FROM public.auth_identities AS identity
                WHERE identity.issuer = p_issuer AND identity.subject = p_subject;
                IF v_user_id IS NOT NULL THEN
                    RETURN v_user_id;
                END IF;
                RAISE;
            END;
        END
        $function$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.sima_consume_oidc_token(p_token_hash bytea, p_expires_at timestamptz)
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE v_rows integer;
        BEGIN
            IF p_token_hash IS NULL OR octet_length(p_token_hash) <> 32
               OR p_expires_at <= now() OR p_expires_at > now() + interval '24 hours' THEN
                RETURN false;
            END IF;
            DELETE FROM public.oidc_token_exchanges WHERE expires_at <= now();
            INSERT INTO public.oidc_token_exchanges (token_hash, expires_at)
            VALUES (p_token_hash, p_expires_at)
            ON CONFLICT (token_hash) DO NOTHING;
            GET DIAGNOSTICS v_rows = ROW_COUNT;
            RETURN v_rows = 1;
        END
        $function$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.sima_create_app_session(
            p_user_id uuid, p_session_hash bytea, p_expires_at timestamptz
        )
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        DECLARE v_session_id uuid;
        BEGIN
            IF p_session_hash IS NULL OR octet_length(p_session_hash) <> 32
               OR p_expires_at <= now() OR p_expires_at > now() + interval '24 hours' THEN
                RAISE EXCEPTION 'invalid session parameters' USING ERRCODE = '22023';
            END IF;
            INSERT INTO public.app_sessions (user_id, session_hash, expires_at)
            VALUES (p_user_id, p_session_hash, p_expires_at)
            RETURNING id INTO v_session_id;
            RETURN v_session_id;
        END
        $function$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.sima_resolve_app_session(p_session_hash bytea)
        RETURNS TABLE(session_id uuid, user_id uuid, expires_at timestamptz)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
            SELECT session.id, session.user_id, session.expires_at
            FROM public.app_sessions AS session
            WHERE session.session_hash = p_session_hash
              AND session.revoked_at IS NULL
              AND session.expires_at > now()
        $function$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.sima_revoke_app_session(p_session_hash bytea)
        RETURNS boolean
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            UPDATE public.app_sessions
            SET revoked_at = now()
            WHERE session_hash = p_session_hash
              AND revoked_at IS NULL
              AND expires_at > now();
            RETURN FOUND;
        END
        $function$;
        """
    )
    op.execute(
        """
        REVOKE ALL ON FUNCTION public.sima_create_oidc_challenge(bytea, bytea, bytea, timestamptz) FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.sima_consume_oidc_challenge(bytea, bytea, bytea) FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.sima_resolve_or_create_identity(text, text) FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.sima_consume_oidc_token(bytea, timestamptz) FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.sima_create_app_session(uuid, bytea, timestamptz) FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.sima_resolve_app_session(bytea) FROM PUBLIC;
        REVOKE ALL ON FUNCTION public.sima_revoke_app_session(bytea) FROM PUBLIC;
        GRANT EXECUTE ON FUNCTION public.sima_create_oidc_challenge(bytea, bytea, bytea, timestamptz) TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_consume_oidc_challenge(bytea, bytea, bytea) TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_resolve_or_create_identity(text, text) TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_consume_oidc_token(bytea, timestamptz) TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_create_app_session(uuid, bytea, timestamptz) TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_resolve_app_session(bytea) TO sima_app;
        GRANT EXECUTE ON FUNCTION public.sima_revoke_app_session(bytea) TO sima_app;
        REVOKE ALL ON TABLE public.auth_identities, public.app_sessions,
            public.oidc_login_challenges, public.oidc_token_exchanges FROM PUBLIC, sima_app;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION public.sima_revoke_app_session(bytea)")
    op.execute("DROP FUNCTION public.sima_resolve_app_session(bytea)")
    op.execute("DROP FUNCTION public.sima_create_app_session(uuid, bytea, timestamptz)")
    op.execute("DROP FUNCTION public.sima_consume_oidc_token(bytea, timestamptz)")
    op.execute("DROP FUNCTION public.sima_resolve_or_create_identity(text, text)")
    op.execute("DROP FUNCTION public.sima_consume_oidc_challenge(bytea, bytea, bytea)")
    op.execute("DROP FUNCTION public.sima_create_oidc_challenge(bytea, bytea, bytea, timestamptz)")
    op.drop_table("oidc_token_exchanges")
    op.drop_table("oidc_login_challenges")
    op.drop_index("ix_app_sessions_user_expires", table_name="app_sessions")
    op.drop_table("app_sessions")
    op.drop_index("ix_auth_identities_user_id", table_name="auth_identities")
    op.drop_table("auth_identities")
