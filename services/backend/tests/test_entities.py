from datetime import UTC
from uuid import uuid4

from core.entities import Entity, SoftDeleteMixin, TimeStampMixin


def test_entity_identity() -> None:
    explicit = uuid4()
    assert Entity(id=explicit).id == explicit
    assert Entity().id != Entity().id


def test_new_record_defaults() -> None:
    timestamps = TimeStampMixin()
    assert timestamps.created_at.tzinfo == UTC
    assert timestamps.updated_at is None
    deletion = SoftDeleteMixin()
    assert not deletion.is_deleted
    assert deletion.deleted_at is None
