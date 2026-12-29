"""Every test carousel has its own folder, so none waits on another one's files.

CI runs the test files beside each other in several processes. A publish reads all
the carousel's files, and answers 409 when one of them is half written.
"""

from __future__ import annotations

from pathlib import Path

from httpx import AsyncClient, Response

from rag_backend.domain.constants.carousel_workflow import (
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.domain.models import CarouselStatus, User, UserRole
from tests.integration.carousel_consolidation.helpers import (
    auth_header,
    create_carousel,
    create_minimal_carousel_artifacts,
    create_user,
    set_carousel_status,
    set_workflow_status,
)


def _leave_half_written(folder: str) -> None:
    """What another process sees between the opening of a file and its last byte."""
    for picture in Path(folder).rglob("*.jpg"):
        picture.write_bytes(b"")


async def _finished(owner: User) -> tuple[str, str]:
    """An approved carousel ready to publish, and the folder of its files."""
    project_id = await create_carousel(owner)
    folder = await create_minimal_carousel_artifacts(project_id)
    await set_workflow_status(project_id, WORKFLOW_STATUS_APPROVED_FOR_PUBLISH)
    await set_carousel_status(project_id, CarouselStatus.COMPLETED)
    return project_id, folder


async def _publish(client: AsyncClient, owner: User, project_id: str) -> Response:
    return await client.post(
        f"/api/carousels/{project_id}/publish", headers=auth_header(owner)
    )


async def test_another_carousels_half_written_files_do_not_stop_a_publish(
    client: AsyncClient,
) -> None:
    owner = await create_user("folders@example.com", UserRole.EDITOR)
    project_id, _ = await _finished(owner)
    _, other_folder = await _finished(owner)
    _leave_half_written(other_folder)

    answer = await _publish(client, owner, project_id)

    assert answer.status_code == 200, answer.text


async def test_its_own_half_written_files_do_stop_it(client: AsyncClient) -> None:
    owner = await create_user("folders@example.com", UserRole.EDITOR)
    project_id, folder = await _finished(owner)
    _leave_half_written(folder)

    answer = await _publish(client, owner, project_id)

    assert answer.status_code == 409
    assert "slide_1.jpg" in answer.text
