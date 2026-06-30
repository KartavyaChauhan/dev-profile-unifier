"""Provider contracts for external developer platforms."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.ingestion.schemas import NormalizedProfile, RawProviderResponse


@dataclass(frozen=True)
class ProviderInfo:
    """Stable provider metadata used for data_source rows and logs."""

    name: str
    slug: str
    base_url: str | None = None


@dataclass(frozen=True)
class ProviderPipeline:
    """A provider client and mapper registered with the orchestrator."""

    client: "ProviderClient"
    mapper: "ProviderMapper"

    @property
    def provider(self) -> ProviderInfo:
        return self.client.provider


class ProviderClient(ABC):
    """HTTP-only contract implemented by every external platform client."""

    @property
    @abstractmethod
    def provider(self) -> ProviderInfo:
        """Return provider identity metadata."""

    @abstractmethod
    def fetch_profile(self, username: str) -> list[RawProviderResponse]:
        """Fetch profile-level payloads for a username."""

    @abstractmethod
    def fetch_activity(self, username: str) -> list[RawProviderResponse]:
        """Fetch activity payloads such as repos, posts, answers, or comments."""

    @abstractmethod
    def fetch_metadata(self, username: str) -> list[RawProviderResponse]:
        """Fetch metadata payloads such as organizations, badges, or tags."""

    def fetch_all(self, username: str) -> list[RawProviderResponse]:
        """Fetch every payload needed for a single provider ingestion."""

        return [
            *self.fetch_profile(username),
            *self.fetch_activity(username),
            *self.fetch_metadata(username),
        ]


class ProviderMapper(ABC):
    """Converts provider payloads into the platform-neutral profile DTO."""

    @property
    @abstractmethod
    def provider(self) -> ProviderInfo:
        """Return provider identity metadata."""

    @abstractmethod
    def to_normalized_profile(
        self,
        username: str,
        raw_responses: list[RawProviderResponse],
    ) -> NormalizedProfile:
        """Map raw provider responses to one normalized profile."""
