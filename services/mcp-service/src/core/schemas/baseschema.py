from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    """Базовый класс транспортных Pydantic-схем."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
