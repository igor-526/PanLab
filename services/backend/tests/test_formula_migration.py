from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import String, create_engine, inspect
from sqlalchemy.pool import NullPool

from models import cosmetic_columns


def test_formula_migration_preserves_manual_columns() -> None:
    scripts = ScriptDirectory(str(Path(__file__).resolve().parents[1] / "migrations"))
    revision = scripts.get_revision("005_formula")
    assert revision is not None and revision.down_revision == "004_dictionary"
    with (
        create_engine("sqlite://", poolclass=NullPool).begin() as connection,
        Operations.context(MigrationContext.configure(connection)),
    ):
        connection.exec_driver_sql("CREATE TABLE cosmetic_columns (title VARCHAR(20) NOT NULL)")
        connection.exec_driver_sql("INSERT INTO cosmetic_columns VALUES ('Объём')")
        revision.module.upgrade()
        fields = {field["name"]: field for field in inspect(connection).get_columns("cosmetic_columns")}
        stored = fields["formula_expression"]["type"]
        model = cosmetic_columns.c.formula_expression.type
        assert isinstance(stored, String) and isinstance(model, String)
        assert stored.length == model.length == 32768
        assert connection.exec_driver_sql("SELECT * FROM cosmetic_columns").one() == ("Объём", None, None)
        connection.exec_driver_sql("INSERT INTO cosmetic_columns VALUES ('Расчёт', '2 * 3', 1)")
        revision.module.downgrade()
        assert connection.exec_driver_sql("SELECT * FROM cosmetic_columns ORDER BY title").all() == [
            ("Объём",),
            ("Расчёт",),
        ]
