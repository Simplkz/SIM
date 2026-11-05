"""Add tenant and legal-entity row-level security for the application role."""

from __future__ import annotations

from alembic import op


revision = "0003_tenant_rls"
down_revision = "0002_oidc_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        GRANT SELECT ON public.users, public.tenants, public.legal_entities,
            public.memberships, public.membership_legal_entity_scopes TO sima_app;

        ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.users FORCE ROW LEVEL SECURITY;
        ALTER TABLE public.tenants ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.tenants FORCE ROW LEVEL SECURITY;
        ALTER TABLE public.legal_entities ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.legal_entities FORCE ROW LEVEL SECURITY;
        ALTER TABLE public.memberships ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.memberships FORCE ROW LEVEL SECURITY;
        ALTER TABLE public.membership_legal_entity_scopes ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public.membership_legal_entity_scopes FORCE ROW LEVEL SECURITY;

        CREATE POLICY users_read_self ON public.users FOR SELECT TO sima_app
            USING (id = NULLIF(current_setting('sima.user_id', true), '')::uuid);
        CREATE POLICY users_migrator_all ON public.users TO sima_migrator
            USING (true) WITH CHECK (true);

        CREATE POLICY tenants_read_member ON public.tenants FOR SELECT TO sima_app
            USING (EXISTS (
                SELECT 1 FROM public.memberships AS membership
                WHERE membership.tenant_id = tenants.id
                  AND membership.user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid
            ));
        CREATE POLICY tenants_migrator_all ON public.tenants TO sima_migrator
            USING (true) WITH CHECK (true);

        CREATE POLICY memberships_read_self ON public.memberships FOR SELECT TO sima_app
            USING (user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid);
        CREATE POLICY memberships_migrator_all ON public.memberships TO sima_migrator
            USING (true) WITH CHECK (true);

        CREATE POLICY legal_entities_read_scoped ON public.legal_entities FOR SELECT TO sima_app
            USING (
                tenant_id = NULLIF(current_setting('sima.tenant_id', true), '')::uuid
                AND EXISTS (
                    SELECT 1 FROM public.membership_legal_entity_scopes AS scope
                    WHERE scope.tenant_id = legal_entities.tenant_id
                      AND scope.legal_entity_id = legal_entities.id
                      AND scope.user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid
                )
            );
        CREATE POLICY legal_entities_migrator_all ON public.legal_entities TO sima_migrator
            USING (true) WITH CHECK (true);

        CREATE POLICY entity_scopes_read_self_active_tenant
            ON public.membership_legal_entity_scopes FOR SELECT TO sima_app
            USING (
                user_id = NULLIF(current_setting('sima.user_id', true), '')::uuid
                AND tenant_id = NULLIF(current_setting('sima.tenant_id', true), '')::uuid
            );
        CREATE POLICY entity_scopes_migrator_all
            ON public.membership_legal_entity_scopes TO sima_migrator
            USING (true) WITH CHECK (true);

        CREATE FUNCTION public.sima_revoke_sessions_after_membership_delete()
        RETURNS trigger
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = pg_catalog, public
        AS $function$
        BEGIN
            UPDATE public.app_sessions
            SET revoked_at = now()
            WHERE user_id = OLD.user_id AND revoked_at IS NULL;
            RETURN OLD;
        END
        $function$;
        REVOKE ALL ON FUNCTION public.sima_revoke_sessions_after_membership_delete() FROM PUBLIC, sima_app;
        CREATE TRIGGER revoke_sessions_after_membership_delete
            AFTER DELETE ON public.memberships
            FOR EACH ROW EXECUTE FUNCTION public.sima_revoke_sessions_after_membership_delete();

        REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON public.users, public.tenants, public.legal_entities,
               public.memberships, public.membership_legal_entity_scopes
            FROM PUBLIC, sima_app;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER revoke_sessions_after_membership_delete ON public.memberships;
        DROP FUNCTION public.sima_revoke_sessions_after_membership_delete();

        DROP POLICY entity_scopes_migrator_all ON public.membership_legal_entity_scopes;
        DROP POLICY entity_scopes_read_self_active_tenant ON public.membership_legal_entity_scopes;
        DROP POLICY legal_entities_migrator_all ON public.legal_entities;
        DROP POLICY legal_entities_read_scoped ON public.legal_entities;
        DROP POLICY memberships_migrator_all ON public.memberships;
        DROP POLICY memberships_read_self ON public.memberships;
        DROP POLICY tenants_migrator_all ON public.tenants;
        DROP POLICY tenants_read_member ON public.tenants;
        DROP POLICY users_migrator_all ON public.users;
        DROP POLICY users_read_self ON public.users;

        ALTER TABLE public.membership_legal_entity_scopes DISABLE ROW LEVEL SECURITY;
        ALTER TABLE public.memberships DISABLE ROW LEVEL SECURITY;
        ALTER TABLE public.legal_entities DISABLE ROW LEVEL SECURITY;
        ALTER TABLE public.tenants DISABLE ROW LEVEL SECURITY;
        ALTER TABLE public.users DISABLE ROW LEVEL SECURITY;

        REVOKE SELECT ON public.users, public.tenants, public.legal_entities,
            public.memberships, public.membership_legal_entity_scopes FROM sima_app;
        """
    )
