"""The design family a new carousel is drawn with."""

from __future__ import annotations

from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import refuse_tenant_carousel


def refuse_design_family(project: CarouselProject) -> None:
    """A company has its own design: raise before a carousel of it takes another."""
    if project.visual_template is not None:
        refuse_tenant_carousel(project)


__all__ = ["refuse_design_family"]
