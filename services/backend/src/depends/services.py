from typing import Annotated

from fastapi import Depends

from core.protocols.repositories import (
    ArticleRepositoryProtocol,
    CosmeticColumnRepositoryProtocol,
    CosmeticRepositoryProtocol,
    FilterPresetRepositoryProtocol,
    FolderRepositoryProtocol,
    IntegrationTokenRepositoryProtocol,
    UserRepositoryProtocol,
    WorkspaceRepositoryProtocol,
)
from core.protocols.utils import (
    IntegrationTokenCodecProtocol,
    PasswordProtocol,
    TokenProtocol,
    TransactionProtocol,
)
from core.services import (
    ArticleService,
    AuthService,
    CosmeticBatchService,
    CosmeticCellService,
    CosmeticColumnService,
    CosmeticIntegrationService,
    CosmeticService,
    CosmeticTableService,
    FilterPresetService,
    FolderService,
    IntegrationColumnService,
    IntegrationFormulaService,
    IntegrationTokenService,
    ProfileService,
    RegistrationService,
    SessionService,
    WorkspaceService,
)
from settings import Settings

from .repositories import (
    get_articles,
    get_cosmetic_columns,
    get_cosmetics,
    get_filter_presets,
    get_folders,
    get_integration_tokens,
    get_users,
    get_workspaces,
)
from .utils import get_integration_token_codec, get_passwords, get_settings, get_tokens, get_transaction


def get_registration(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    workspaces: Annotated[WorkspaceRepositoryProtocol, Depends(get_workspaces)],
    passwords: Annotated[PasswordProtocol, Depends(get_passwords)],
    tokens: Annotated[TokenProtocol, Depends(get_tokens)],
) -> RegistrationService:
    return RegistrationService(users, workspaces, passwords, tokens)


def get_auth(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    passwords: Annotated[PasswordProtocol, Depends(get_passwords)],
    tokens: Annotated[TokenProtocol, Depends(get_tokens)],
) -> AuthService:
    return AuthService(users, passwords, tokens)


def get_profile(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    passwords: Annotated[PasswordProtocol, Depends(get_passwords)],
) -> ProfileService:
    return ProfileService(users, passwords)


def get_session_service(
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    tokens: Annotated[TokenProtocol, Depends(get_tokens)],
) -> SessionService:
    return SessionService(users, tokens)


def get_folder_service(folders: Annotated[FolderRepositoryProtocol, Depends(get_folders)]) -> FolderService:
    return FolderService(folders)


def get_article_service(articles: Annotated[ArticleRepositoryProtocol, Depends(get_articles)]) -> ArticleService:
    return ArticleService(articles)


def get_cosmetic_service(rows: Annotated[CosmeticRepositoryProtocol, Depends(get_cosmetics)]) -> CosmeticService:
    return CosmeticService(rows)


def get_filter_preset_service(
    presets: Annotated[FilterPresetRepositoryProtocol, Depends(get_filter_presets)],
) -> FilterPresetService:
    return FilterPresetService(presets)


def get_cosmetic_column_service(
    columns: Annotated[CosmeticColumnRepositoryProtocol, Depends(get_cosmetic_columns)],
    presets: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> CosmeticColumnService:
    return CosmeticColumnService(columns, presets)


def get_cosmetic_cell_service(
    rows: Annotated[CosmeticRepositoryProtocol, Depends(get_cosmetics)],
    columns: Annotated[CosmeticColumnRepositoryProtocol, Depends(get_cosmetic_columns)],
) -> CosmeticCellService:
    return CosmeticCellService(rows, columns)


def get_cosmetic_table_service(
    rows: Annotated[CosmeticRepositoryProtocol, Depends(get_cosmetics)],
    columns: Annotated[CosmeticColumnRepositoryProtocol, Depends(get_cosmetic_columns)],
    presets: Annotated[FilterPresetService, Depends(get_filter_preset_service)],
) -> CosmeticTableService:
    return CosmeticTableService(rows, columns, presets)


def get_integration_token(
    tokens: Annotated[IntegrationTokenRepositoryProtocol, Depends(get_integration_tokens)],
    users: Annotated[UserRepositoryProtocol, Depends(get_users)],
    codec: Annotated[IntegrationTokenCodecProtocol, Depends(get_integration_token_codec)],
) -> IntegrationTokenService:
    return IntegrationTokenService(tokens, users, codec)


def get_cosmetic_integration_service(
    table: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
) -> CosmeticIntegrationService:
    return CosmeticIntegrationService(table)


def get_integration_column_service(
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
    columns: Annotated[CosmeticColumnRepositoryProtocol, Depends(get_cosmetic_columns)],
    rows: Annotated[CosmeticRepositoryProtocol, Depends(get_cosmetics)],
) -> IntegrationColumnService:
    return IntegrationColumnService(service, columns, rows)


def get_integration_formula_service(
    service: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
    table: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
    columns: Annotated[CosmeticColumnRepositoryProtocol, Depends(get_cosmetic_columns)],
    editor: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
) -> IntegrationFormulaService:
    return IntegrationFormulaService(service, table, columns, editor)


def get_cosmetic_batch_service(
    transaction: Annotated[TransactionProtocol, Depends(get_transaction)],
    rows: Annotated[CosmeticService, Depends(get_cosmetic_service)],
    cells: Annotated[CosmeticCellService, Depends(get_cosmetic_cell_service)],
    columns: Annotated[CosmeticColumnService, Depends(get_cosmetic_column_service)],
    editor: Annotated[IntegrationColumnService, Depends(get_integration_column_service)],
    formulas: Annotated[IntegrationFormulaService, Depends(get_integration_formula_service)],
    table: Annotated[CosmeticTableService, Depends(get_cosmetic_table_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CosmeticBatchService:
    return CosmeticBatchService(
        transaction, rows, cells, columns, editor, formulas, table, settings.batch_timeout_seconds
    )


def get_workspace_service(
    workspaces: Annotated[WorkspaceRepositoryProtocol, Depends(get_workspaces)],
) -> WorkspaceService:
    return WorkspaceService(workspaces)
