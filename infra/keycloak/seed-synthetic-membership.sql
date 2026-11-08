\set ON_ERROR_STOP on
BEGIN;

-- These fixed UUIDs and the matching Keycloak subject are test-only.
INSERT INTO public.users (id)
VALUES ('11111111-1111-4111-8111-111111111111')
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.tenants (id, display_name)
VALUES ('22222222-2222-4222-8222-222222222222', 'SIM synthetic local tenant')
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.legal_entities (id, tenant_id, display_name)
VALUES (
    '33333333-3333-4333-8333-333333333333',
    '22222222-2222-4222-8222-222222222222',
    'SIM synthetic local legal entity'
)
ON CONFLICT (tenant_id, id) DO NOTHING;

INSERT INTO public.auth_identities (user_id, issuer, subject)
VALUES (
    '11111111-1111-4111-8111-111111111111',
    'http://127.0.0.1:8080/realms/sim-dev',
    '11111111-1111-4111-8111-111111111111'
)
ON CONFLICT (issuer, subject) DO NOTHING;

INSERT INTO public.memberships (tenant_id, user_id)
VALUES (
    '22222222-2222-4222-8222-222222222222',
    '11111111-1111-4111-8111-111111111111'
)
ON CONFLICT (tenant_id, user_id) DO NOTHING;

INSERT INTO public.membership_legal_entity_scopes (tenant_id, user_id, legal_entity_id)
VALUES (
    '22222222-2222-4222-8222-222222222222',
    '11111111-1111-4111-8111-111111111111',
    '33333333-3333-4333-8333-333333333333'
)
ON CONFLICT (tenant_id, user_id, legal_entity_id) DO NOTHING;

DO $check$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM public.auth_identities
        WHERE issuer = 'http://127.0.0.1:8080/realms/sim-dev'
          AND subject = '11111111-1111-4111-8111-111111111111'
          AND user_id = '11111111-1111-4111-8111-111111111111'
    ) THEN
        RAISE EXCEPTION 'synthetic Keycloak identity is already mapped differently';
    END IF;
END
$check$;

COMMIT;
