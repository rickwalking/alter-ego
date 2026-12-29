"""Where a photo a person sends is kept.

Gherkin: tests/features/photo_for_drawing_ae0774.feature
"""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_backend.domain.models import CarouselProject
from rag_backend.modules.slide_editor.public import (
    CODE_WAITING_FOR_PICTURES,
    EditorRefusalError,
    NewPicture,
    keep_picture,
)
from tests.support.insurance_deployment import insurance_project, serve_insurance

PHOTO = NewPicture(b"photo", ".jpg")


# Scenario: The first photo of a company's carousel
def test_the_folder_of_a_companys_photos_is_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve_insurance(monkeypatch)
    project = insurance_project(output_dir=str(tmp_path / "carousel"))
    picture = keep_picture(project, PHOTO)
    kept = tmp_path / "carousel/images/chosen" / picture
    assert kept.read_bytes() == b"photo"
    assert keep_picture(project, PHOTO) == picture


# Scenario: A carousel whose pictures are not made yet
def test_a_carousel_without_its_pictures_takes_none(tmp_path: Path) -> None:
    project = CarouselProject(topic="t", audience="a", niche="n")
    project.output_dir = str(tmp_path)
    with pytest.raises(EditorRefusalError) as refused:
        keep_picture(project, PHOTO)
    assert refused.value.code == CODE_WAITING_FOR_PICTURES
    assert not (tmp_path / "images").exists()


def test_a_company_carousel_without_a_place_for_files_waits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    with pytest.raises(EditorRefusalError):
        keep_picture(insurance_project(), PHOTO)
