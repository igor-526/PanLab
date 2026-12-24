from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import String, create_engine, inspect
from sqlalchemy.pool import NullPool

from core.entities import ColumnType
from models import cosmetic_columns


def test_dictionary_migration() -> None:
    scripts = ScriptDirectory(str(Path(__file__).resolve().parents[1] / "migrations"))
    revision = scripts.get_revision("004_dictionary")
    assert revision is not None
    with (
        create_engine("sqlite://", poolclass=NullPool).begin() as connection,
        Operations.context(MigrationContext.configure(connection)),
    ):
        connection.exec_driver_sql("CREATE TABLE cosmetic_columns (type VARCHAR(8) NOT NULL, title VARCHAR(20))")
        connection.exec_driver_sql("INSERT INTO cosmetic_columns VALUES ('datetime', 'Дата')")
        revision.module.upgrade()
        fields = {field["name"]: field for field in inspect(connection).get_columns("cosmetic_columns")}
        database_type = fields["type"]["type"]
        model_type = cosmetic_columns.c.type.type
        assert isinstance(database_type, String) and isinstance(model_type, String)
        assert database_type.length == model_type.length == len(ColumnType.DICTIONARY)
        assert connection.exec_driver_sql("SELECT * FROM cosmetic_columns").one() == ("datetime", "Дата", None, None)
        connection.exec_driver_sql("INSERT INTO cosmetic_columns (type) VALUES ('dictionary')")
        with pytest.raises(RuntimeError, match="Откат невозможен"):
            revision.module.downgrade()
        connection.exec_driver_sql("DELETE FROM cosmetic_columns WHERE type = 'dictionary'")
        revision.module.downgrade()
        assert connection.exec_driver_sql("SELECT * FROM cosmetic_columns").one() == ("datetime", "Дата")
