"""The services the public chat may talk about: offers, prices and terms.

``service_catalog.json`` is a copy of what the site publishes, because the
frontend and the backend are built apart. Do not edit it by hand: the frontend
test ``src/constants/service-catalog.contract.test.ts`` writes it and fails when
it differs from the site.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

_CATALOG_FILE = Path(__file__).with_name("service_catalog.json")


class _Published(BaseModel):
    """Published data: every field is required and an unknown one is an error."""

    model_config = ConfigDict(alias_generator=to_camel, extra="forbid", frozen=True)


class LocalizedText(_Published):
    """One text in both languages of the site."""

    en: str
    pt: str


class LocalizedAmount(_Published):
    """An amount set for each language, not converted."""

    en: int
    pt: int


class ServicePrice(_Published):
    """A published price."""

    amount: LocalizedAmount
    unit: str
    type: str
    max_hours: int | None


class PublishedService(_Published):
    """One service; ``price`` is ``None`` when none is published."""

    id: str
    price: ServicePrice | None
    booking_path: str
    name: LocalizedText
    summary: LocalizedText
    price_text: LocalizedText


class PartnerItem(_Published):
    """One step of a first project with an agency, or one term of the work."""

    name: LocalizedText
    text: LocalizedText


class Partnership(_Published):
    """What the partner page says."""

    intro: LocalizedText
    steps: tuple[PartnerItem, ...]
    terms: tuple[PartnerItem, ...]


class SitePaths(_Published):
    """The pages the chat links to."""

    book: str
    partners: str


class ServiceCatalog(_Published):
    """Everything the chat may say about the services."""

    currency: LocalizedText
    services: tuple[PublishedService, ...]
    first_call: LocalizedText
    partners: Partnership
    paths: SitePaths

    def service(self, service_id: str) -> PublishedService:
        """The service with this id; ``KeyError`` when it is not offered."""
        return {service.id: service for service in self.services}[service_id]


@lru_cache(maxsize=1)
def load_service_catalog() -> ServiceCatalog:
    """The published services, read once."""
    return ServiceCatalog.model_validate_json(_CATALOG_FILE.read_text(encoding="utf-8"))
