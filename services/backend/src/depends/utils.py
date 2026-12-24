from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from core.protocols.utils import IntegrationTokenCodecProtocol, PasswordProtocol, TransactionProtocol
from settings import Settings
from utils.database import get_session
from utils.integration_tokens import IntegrationTokenCodec
from utils.passwords import Passwords
from utils.tokens import TokenCookies
from utils.transaction import Transaction


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_passwords() -> PasswordProtocol:
    return Passwords()


def get_tokens(
    request: Request, response: Response, settings: Annotated[Settings, Depends(get_settings)]
) -> TokenCookies:
    return TokenCookies(request, response, settings)


def get_integration_token_codec() -> IntegrationTokenCodecProtocol:
    return IntegrationTokenCodec()


def get_transaction(session: Annotated[AsyncSession, Depends(get_session, scope="function")]) -> TransactionProtocol:
    return Transaction(session)
