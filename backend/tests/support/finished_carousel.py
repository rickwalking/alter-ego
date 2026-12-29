"""A finished carousel without faults, to break one thing at a time."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from PIL import Image

from rag_backend.application.services.carousel.final_review_checks import (
    FinalReview,
    FinishedCarousel,
    review_finished,
)
from rag_backend.application.services.carousel_template.identity import slide_identity
from rag_backend.domain.models import CarouselProject, PersonaProfile
from tests.support.slide_editor import new_project, review_state

Json = dict[str, object]
PICTURE_SIZE = 64


def draw_scene(file: Path) -> None:
    """A picture with something on it."""
    file.parent.mkdir(parents=True, exist_ok=True)
    Image.linear_gradient("L").resize((PICTURE_SIZE, PICTURE_SIZE)).convert("RGB").save(
        file, "JPEG"
    )


class Finished:
    """One finished personal carousel with its files under ``folder``."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.project: CarouselProject = new_project(
            None, output_dir=str(folder), persona_id="persona"
        )
        self.state: Json = review_state(None, "final_review")
        self.persona: PersonaProfile | None = PersonaProfile(
            name=slide_identity(self.project).name
        )
        for number in range(1, len(self.slides) + 1):
            draw_scene(self.picture(number))

    @property
    def slides(self) -> list[Json]:
        return cast(list[Json], self.state["localized_slides"])

    def picture(self, number: int) -> Path:
        return self.folder / "images" / f"slide_{number}.jpg"

    def copy(self, number: int, language: str = "pt") -> Json:
        """The texts of one slide, to change them."""
        return cast(Json, self.slides[number - 1][f"presentation_{language}"])

    def review(self) -> FinalReview:
        return review_finished(FinishedCarousel(self.project, self.state, self.persona))

    def found(self) -> set[tuple[str, int | None, str | None, str | None]]:
        return {
            (point.code, point.slide_index, point.locale, point.field)
            for point in self.review().points
        }


__all__ = ["Finished", "draw_scene"]
