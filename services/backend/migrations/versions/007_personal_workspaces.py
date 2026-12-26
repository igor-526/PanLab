"""Несколько пространств на аккаунт и единая база знаний."""

import sqlalchemy as sa
from alembic import op

revision = "007_personal_workspaces"
down_revision = "006_integration_token"

_KNOWLEDGE_TABLES = ("folders", "articles")
_COSMETIC_TABLES = ("cosmetics", "cosmetic_columns")


def _replace_knowledge_scope(old: str, new: str, target: str) -> None:
    for table in reversed(_KNOWLEDGE_TABLES):
        op.drop_constraint(f"{table}_{old}_uuid_parent_uuid_fkey", table, type_="foreignkey")
    op.drop_constraint(f"folders_{old}_uuid_uuid_key", "folders", type_="unique")
    for table in _KNOWLEDGE_TABLES:
        op.alter_column(table, f"{new}_uuid", nullable=False)
        op.drop_constraint(f"{table}_{old}_uuid_fkey", table, type_="foreignkey")
        op.drop_index(f"ix_{table}_{old}_parent", table_name=table)
        op.drop_column(table, f"{old}_uuid")
        op.create_foreign_key(f"{table}_{new}_uuid_fkey", table, target, [f"{new}_uuid"], ["uuid"])
        op.create_index(f"ix_{table}_{new}_parent", table, [f"{new}_uuid", "parent_uuid"])
    op.create_unique_constraint(f"folders_{new}_uuid_uuid_key", "folders", [f"{new}_uuid", "uuid"])
    for table in _KNOWLEDGE_TABLES:
        op.create_foreign_key(
            f"{table}_{new}_uuid_parent_uuid_fkey",
            table,
            "folders",
            [f"{new}_uuid", "parent_uuid"],
            [f"{new}_uuid", "uuid"],
        )


def _set_cosmetics_cascade(*, enabled: bool) -> None:
    for table in _COSMETIC_TABLES:
        name = f"{table}_workspace_uuid_fkey"
        op.drop_constraint(name, table, type_="foreignkey")
        op.create_foreign_key(
            name, table, "workspaces", ["workspace_uuid"], ["uuid"], ondelete="CASCADE" if enabled else None
        )


def upgrade() -> None:
    op.add_column("workspaces", sa.Column("name", sa.String(100), nullable=False, server_default=sa.text("'Личное'")))
    op.add_column("workspaces", sa.Column("is_primary", sa.Boolean, nullable=False, server_default=sa.true()))
    op.alter_column("workspaces", "name", server_default=None)
    op.alter_column("workspaces", "is_primary", server_default=None)

    for table in _KNOWLEDGE_TABLES:
        op.add_column(table, sa.Column("user_uuid", sa.Uuid))
        op.execute(
            f"UPDATE {table} SET user_uuid = users.uuid FROM workspaces JOIN users ON users.id = workspaces.user_id "
            f"WHERE {table}.workspace_uuid = workspaces.uuid"
        )
    _replace_knowledge_scope("workspace", "user", "users")
    _set_cosmetics_cascade(enabled=True)

    op.create_index("ix_workspaces_user_id", "workspaces", ["user_id"])
    op.create_index(
        "uq_workspaces_primary_user", "workspaces", ["user_id"], unique=True, postgresql_where=sa.text("is_primary")
    )
    op.drop_constraint("workspaces_user_id_key", "workspaces", type_="unique")


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            LOCK TABLE workspaces IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (
                SELECT 1 FROM users LEFT JOIN workspaces ON workspaces.user_id = users.id
                GROUP BY users.id HAVING count(workspaces.id) <> 1
            ) THEN
                RAISE EXCEPTION 'Для отката нужен ровно один воркспейс на аккаунт';
            END IF;
        END
        $$;
        """
    )
    op.create_unique_constraint("workspaces_user_id_key", "workspaces", ["user_id"])
    for table in _KNOWLEDGE_TABLES:
        op.add_column(table, sa.Column("workspace_uuid", sa.Uuid))
        op.execute(
            f"UPDATE {table} SET workspace_uuid = workspaces.uuid FROM users JOIN workspaces "
            f"ON workspaces.user_id = users.id WHERE {table}.user_uuid = users.uuid"
        )
    _replace_knowledge_scope("user", "workspace", "workspaces")
    _set_cosmetics_cascade(enabled=False)
    op.drop_index("uq_workspaces_primary_user", table_name="workspaces")
    op.drop_index("ix_workspaces_user_id", table_name="workspaces")
    op.drop_column("workspaces", "is_primary")
    op.drop_column("workspaces", "name")
