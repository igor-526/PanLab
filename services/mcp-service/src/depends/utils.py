from functools import lru_cache

import httpx2

from core.protocols.utils import GuideProtocol
from settings import Settings
from utils.guides import GuideFiles


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_http_client() -> httpx2.AsyncClient:
    """Единый клиент backend с таймаутами. Токен добавляется в каждый запрос отдельно."""
    timeout = httpx2.Timeout(10.0, connect=3.0)
    return httpx2.AsyncClient(base_url=get_settings().backend_url.rstrip("/"), timeout=timeout)


def get_guide_files() -> GuideProtocol:
    return GuideFiles(get_settings().guides_dir)
