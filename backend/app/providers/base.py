"""Abstract interfaces every AI provider adapter must implement."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ImageRequest:
    prompt: str
    reference_images: list[bytes] = field(default_factory=list)
    variations: int = 1
    width: int = 1024
    height: int = 1024
    # Which aspects of a reference image must be preserved when editing.
    preserve: frozenset[str] = frozenset()  # e.g. {"color", "shape", "proportion", "yarn_texture"}


@dataclass(frozen=True)
class GeneratedImage:
    data: bytes
    mime_type: str
    provider: str
    model: str


@dataclass(frozen=True)
class TextRequest:
    system: str
    prompt: str
    max_tokens: int = 4096


@dataclass(frozen=True)
class GeneratedText:
    text: str
    provider: str
    model: str


class ProviderNotConfiguredError(RuntimeError):
    """Raised when a feature needs an AI provider that has no API key set."""


class ImageProvider(ABC):
    name: str

    @abstractmethod
    def generate(self, request: ImageRequest) -> list[GeneratedImage]: ...


class TextProvider(ABC):
    name: str

    @abstractmethod
    def generate(self, request: TextRequest) -> GeneratedText: ...
