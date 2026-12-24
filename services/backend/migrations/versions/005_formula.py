"""Хранение правил расчёта без сохранения результатов в ячейках."""

import sqlalchemy as sa
from alembic import op

revision = "005_formula"
down_revision = "004_dictionary"


def upgrade() -> None:
    with op.batch_alter_table("cosmetic_columns") as columns:
        columns.add_column(sa.Column("formula_expression", sa.String(32768)))
        columns.add_column(sa.Column("formula_revision", sa.BigInteger))


def downgrade() -> None:
    with op.batch_alter_table("cosmetic_columns") as columns:
        columns.drop_column("formula_revision")
        columns.drop_column("formula_expression")
