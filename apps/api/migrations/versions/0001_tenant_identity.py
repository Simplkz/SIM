"""Create tenant, user, legal entity and membership identity schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_tenant_identity"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_table(
        "tenants",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("char_length(btrim(display_name)) > 0",
                           name="ck_tenants_display_name_nonempty"),
    )
    op.create_table(
        "legal_entities",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("char_length(btrim(display_name)) > 0",
                           name="ck_legal_entities_display_name_nonempty"),
        sa.UniqueConstraint("tenant_id", "id", name="uq_legal_entities_tenant_id"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"],
                                name="fk_legal_entities_tenant", ondelete="CASCADE"),
    )
    op.create_index("ix_legal_entities_tenant_id", "legal_entities", ["tenant_id", "id"])
    op.create_table(
        "memberships",
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("tenant_id", "user_id", name="pk_memberships_tenant_user"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"],
                                name="fk_memberships_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"],
                                name="fk_memberships_user", ondelete="CASCADE"),
    )
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"])
    op.create_table(
        "membership_legal_entity_scopes",
        sa.Column("tenant_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("legal_entity_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("tenant_id", "user_id", "legal_entity_id",
                                name="pk_membership_legal_entity_scopes"),
        sa.ForeignKeyConstraint(["tenant_id", "user_id"],
                                ["memberships.tenant_id", "memberships.user_id"],
                                name="fk_membership_scopes_membership", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id", "legal_entity_id"],
                                ["legal_entities.tenant_id", "legal_entities.id"],
                                name="fk_membership_scopes_legal_entity", ondelete="CASCADE"),
    )
    op.create_index("ix_membership_scopes_legal_entity",
                    "membership_legal_entity_scopes", ["tenant_id", "legal_entity_id"])


def downgrade() -> None:
    op.drop_index("ix_membership_scopes_legal_entity",
                  table_name="membership_legal_entity_scopes")
    op.drop_table("membership_legal_entity_scopes")
    op.drop_index("ix_memberships_user_id", table_name="memberships")
    op.drop_table("memberships")
    op.drop_index("ix_legal_entities_tenant_id", table_name="legal_entities")
    op.drop_table("legal_entities")
    op.drop_table("tenants")
    op.drop_table("users")
