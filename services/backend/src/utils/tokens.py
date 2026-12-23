from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

import jwt
from fastapi import Request, Response

from core.exceptions import UnauthorizedError
from settings import Settings


class TokenCookies:
    def __init__(self, request: Request, response: Response, settings: Settings) -> None:
        self._request = request
        self._response = response
        self._settings = settings

    def issue(self, user_id: UUID, version: int) -> None:
        settings = self._settings
        for purpose, seconds in (
            ("access", settings.access_token_expire_minutes * 60),
            ("refresh", settings.refresh_token_expire_days * 86400),
        ):
            payload = {
                "sub": str(user_id),
                "token_type": purpose,
                "token_version": version,
                "exp": datetime.now(UTC) + timedelta(seconds=seconds),
                "jti": str(uuid4()),
            }
            token = jwt.encode(payload, settings.jwt_secret_key.get_secret_value(), algorithm=settings.jwt_algorithm)
            self._response.set_cookie(
                f"{purpose}_token",
                token,
                max_age=seconds,
                path="/",
                httponly=True,
                secure=not settings.debug,
                samesite="lax",
            )

    def clear(self) -> None:
        for name in ("access_token", "refresh_token"):
            self._response.delete_cookie(
                name, path="/", httponly=True, secure=not self._settings.debug, samesite="lax"
            )

    def read(self, purpose: Literal["access", "refresh"]) -> tuple[UUID, int]:
        message = "Пользователь не авторизован" if purpose == "access" else "Сессия истекла. Выполните вход повторно"
        token = self._request.cookies.get(f"{purpose}_token")
        if not token:
            raise UnauthorizedError(message)
        try:
            claims = jwt.decode(
                token,
                self._settings.jwt_secret_key.get_secret_value(),
                algorithms=[self._settings.jwt_algorithm],
                options={"require": ["sub", "exp", "token_type", "token_version"]},
            )
            if claims["token_type"] != purpose or type(claims["token_version"]) is not int:
                raise UnauthorizedError(message)
            return UUID(claims["sub"]), claims["token_version"]
        except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError) as exc:
            raise UnauthorizedError(message) from exc
