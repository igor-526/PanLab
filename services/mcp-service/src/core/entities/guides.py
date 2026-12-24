from dataclasses import dataclass
from enum import StrEnum


class GuideTopic(StrEnum):
    FORMULAS = "formulas"
    BATCH = "batch"


@dataclass(frozen=True)
class GuideEntry:
    title: str
    when: str
    file: str


# Новая тема: значение GuideTopic, запись здесь и файл в каталоге руководств. Остальное строится из реестра.
GUIDES: dict[GuideTopic, GuideEntry] = {
    GuideTopic.FORMULAS: GuideEntry(
        title="Formula language",
        when="before writing, validating or changing a formula column (col, ifelse, dates, limits, examples)",
        file="formulas.md",
    ),
    GuideTopic.BATCH: GuideEntry(
        title="Batch operations",
        when="before importing or changing many rows or columns, bulk deleting or bulk updating by filter",
        file="batch.md",
    ),
}
