from hashlib import sha256
from secrets import token_urlsafe


class IntegrationTokenCodec:
    """Выпуск токена pl_ + 32 случайных байта и его SHA-256. Соль не нужна при 256 битах энтропии."""

    prefix = "pl_"

    def generate(self) -> str:
        return self.prefix + token_urlsafe(32)

    def digest(self, token: str) -> str:
        return sha256(token.encode()).hexdigest()
