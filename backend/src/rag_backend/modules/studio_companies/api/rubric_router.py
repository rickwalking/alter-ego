"""``/business-profile/rubrics``: the quality rubrics of the company at work.

A company's people with the role that creates carousels may read and change them, and so
may an administrator who works in the company. A rubric of anybody else answers like an
unknown one. The owner's own studio keeps its rubrics under ``/rubrics``.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from rag_backend.api.dependencies.auth import require_editor_or_admin
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.schemas.persona_rubric import QualityRubricResponse
from rag_backend.modules.business_profile import chosen_profile, starting_rubric
from rag_backend.modules.studio_companies.api.dependencies import (
    CompanyWork,
    OneRubric,
    Session,
)
from rag_backend.modules.studio_companies.api.schemas import (
    CompanyRubricInput,
    CompanyRubricsResponse,
    not_stored_yet,
)
from rag_backend.modules.studio_companies.constants import (
    PATH_COMPANY_RUBRIC,
    PATH_COMPANY_RUBRICS,
    RATE_LIMIT_RUBRICS,
    STUDIO_COMPANIES_TAG,
)
from rag_backend.modules.studio_companies.infrastructure.rubric_rows import (
    first_rubric,
    rubrics_of,
)
from rag_backend.modules.studio_companies.rubrics import (
    add_rubric,
    change_rubric,
    remove_rubric,
)

router = APIRouter(
    tags=[STUDIO_COMPANIES_TAG], dependencies=[Depends(require_editor_or_admin)]
)
Work = Annotated[CompanyWork, Depends()]
One = Annotated[OneRubric, Depends()]


async def _first(session: Session) -> list[QualityRubricResponse]:
    """The rubric of the studio, as it is stored or as it will be."""
    profile = chosen_profile()
    starter = starting_rubric(profile)
    row = None if starter is None else await first_rubric(session, starter.name)
    if row is None:
        return not_stored_yet(profile)
    shown = QualityRubricResponse.model_validate(row)
    return [shown.model_copy(update={"is_default": True})]


@router.get(PATH_COMPANY_RUBRICS, summary="The rubrics of the company")
async def list_company_rubrics(work: Work) -> CompanyRubricsResponse:
    """The rubric of the studio, then the company's own, the oldest first."""
    own = [
        QualityRubricResponse.model_validate(row)
        for row in await rubrics_of(work.session, work.company)
    ]
    return CompanyRubricsResponse.of([*await _first(work.session), *own])


@router.post(
    PATH_COMPANY_RUBRICS,
    status_code=status.HTTP_201_CREATED,
    summary="Add a rubric of the company",
    responses={409: {"description": "The company has all it may have"}},
)
@limiter.limit(RATE_LIMIT_RUBRICS)
async def add_company_rubric(
    request: Request, body: CompanyRubricInput, work: Work
) -> QualityRubricResponse:
    """It counts for the carousels created with it, never for others."""
    del request
    made = await add_rubric(work.session, work.company, body.wanted())
    await work.session.commit()
    await work.session.refresh(made)
    return QualityRubricResponse.model_validate(made)


@router.put(
    PATH_COMPANY_RUBRIC,
    summary="Change a rubric of the company",
    responses={404: {"description": "The company has no such rubric"}},
)
@limiter.limit(RATE_LIMIT_RUBRICS)
async def change_company_rubric(
    request: Request, body: CompanyRubricInput, one: One
) -> QualityRubricResponse:
    """Carousels that use it keep the one before, and the answer then has a new id."""
    del request
    made = await change_rubric(one.session, one.company, (one.rubric_id, body.wanted()))
    await one.session.commit()
    await one.session.refresh(made)
    return QualityRubricResponse.model_validate(made)


@router.delete(
    PATH_COMPANY_RUBRIC,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a rubric of the company",
    responses={404: {"description": "The company has no such rubric"}},
)
async def remove_company_rubric(one: One) -> None:
    """It is not offered any more; carousels that use it keep it."""
    await remove_rubric(one.session, one.company, one.rubric_id)
    await one.session.commit()


__all__ = ["router"]
