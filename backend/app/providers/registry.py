"""Looks up the configured provider adapters.

Phase 0 registers no concrete adapters, so every lookup reports "not
configured" honestly instead of returning simulated results.
"""

from app.core.config import Settings
from app.providers.base import ImageProvider, ProviderNotConfiguredError, TextProvider

IMAGE_PROVIDERS: dict[str, type[ImageProvider]] = {}
TEXT_PROVIDERS: dict[str, type[TextProvider]] = {}


def provider_status(settings: Settings) -> dict[str, dict[str, object]]:
    """Safe-to-expose status. Never includes key values."""

    def one(kind: str, name: str, key, registry: dict) -> dict[str, object]:
        return {
            "kind": kind,
            "provider": name,
            "adapter_available": name in registry,
            "api_key_present": bool(key and key.get_secret_value()),
            "verified": False,
        }

    return {
        "image": one("image", settings.image_provider, settings.image_api_key, IMAGE_PROVIDERS),
        "text": one("text", settings.text_provider, settings.text_api_key, TEXT_PROVIDERS),
    }


def get_image_provider(settings: Settings) -> ImageProvider:
    cls = IMAGE_PROVIDERS.get(settings.image_provider)
    if cls is None or settings.image_api_key is None:
        raise ProviderNotConfiguredError("No image generation provider is configured.")
    return cls()  # pragma: no cover - no adapters yet


def get_text_provider(settings: Settings) -> TextProvider:
    cls = TEXT_PROVIDERS.get(settings.text_provider)
    if cls is None or settings.text_api_key is None:
        raise ProviderNotConfiguredError("No text generation provider is configured.")
    return cls()  # pragma: no cover - no adapters yet
