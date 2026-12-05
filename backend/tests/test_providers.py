import pytest

from app.core.config import Settings
from app.providers.base import ProviderNotConfiguredError
from app.providers.registry import get_image_provider, get_text_provider


def test_unconfigured_providers_raise_instead_of_faking():
    s = Settings(THREADELLE_IMAGE_PROVIDER="none", THREADELLE_TEXT_PROVIDER="none")
    with pytest.raises(ProviderNotConfiguredError):
        get_image_provider(s)
    with pytest.raises(ProviderNotConfiguredError):
        get_text_provider(s)
