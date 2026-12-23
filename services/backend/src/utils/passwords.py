from asyncio import to_thread
from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes

from pydantic import SecretStr


class Passwords:
    """PBKDF2-SHA256 с независимой солью. Расчёт вынесен из цикла событий."""

    iterations = 600_000

    @staticmethod
    async def _derive(password: SecretStr, salt: bytes, iterations: int) -> bytes:
        return await to_thread(pbkdf2_hmac, "sha256", password.get_secret_value().encode(), salt, iterations)

    async def hash(self, password: SecretStr) -> SecretStr:
        salt = token_bytes(16)
        derived = await self._derive(password, salt, self.iterations)
        return SecretStr(f"pbkdf2_sha256${self.iterations}${salt.hex()}${derived.hex()}")

    async def verify(self, password: SecretStr, encoded: SecretStr) -> bool:
        algorithm, iterations, salt, expected = encoded.get_secret_value().split("$")
        if algorithm != "pbkdf2_sha256":
            raise ValueError("Неизвестный алгоритм хеширования пароля")
        actual = await self._derive(password, bytes.fromhex(salt), int(iterations))
        return compare_digest(actual, bytes.fromhex(expected))
