"""Режим выбора и упорядоченные варианты колонки-справочника."""

import sqlalchemy as sa
from alembic import op

revision = "004_dictionary"
down_revision = "003_cosmetics"


def upgrade() -> None:
    with op.batch_alter_table("cosmetic_columns") as columns:
        columns.alter_column("type", existing_type=sa.String(8), type_=sa.String(10))
        columns.add_column(sa.Column("multiple", sa.Boolean))
        columns.add_column(sa.Column("options", sa.JSON(none_as_null=True)))


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT 1 FROM cosmetic_columns WHERE type = 'dictionary' LIMIT 1")):
        raise RuntimeError("Откат невозможен, пока существуют колонки-справочники")
    with op.batch_alter_table("cosmetic_columns") as columns:
        columns.alter_column("type", existing_type=sa.String(10), type_=sa.String(8))
        columns.drop_column("options")
        columns.drop_column("multiple")
