"""The photo rotation and the written scene of an automatic cover.

Feature: Varied automatic covers (AE-0689)
(tests/features/autopilot_varied_covers_ae0689.feature). The LLM is scripted.
"""

from __future__ import annotations

import asyncio
import json
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from rag_backend.application.services.carousel.cover_photo_rotation import (
    rotate_photos,
)
from rag_backend.application.services.carousel.cover_prompt_ideas_service import (
    CoverIdeasPorts,
    CoverIdeasRequest,
    CoverPromptIdeasService,
    parse_scenes,
)
from rag_backend.application.services.carousel.cover_scene_rules import (
    SceneRules,
    describes_person,
    looks_alike,
)
from rag_backend.domain.constants.cover_prompt_ideas import IdeaLocale
from rag_backend.domain.models.cover_scene import CoverScene

_START = datetime(2026, 12, 1, tzinfo=UTC)

BLACK_JACKET = CoverScene(
    location="escritório com mesa de madeira",
    wardrobe="jaqueta preta de couro",
    pose="sentado digitando no notebook",
    angle="plano médio, 50mm",
    light="luz de janela",
    prompt="Plano médio à mesa de um escritório, jaqueta preta de couro",
)
MARKET = {
    "location": "feira livre coberta",
    "wardrobe": "camisa de linho verde",
    "pose": "caminhando com uma sacola",
    "angle": "corpo inteiro, 35mm",
    "light": "sol da manhã",
    "prompt": "Camisa de linho verde numa feira livre, sacola de papel com robôs",
}


def _alike(**changes: str) -> dict[str, str]:
    return {**MARKET, **changes}


def _answer(*ideas: object) -> str:
    return json.dumps({"ideas": list(ideas)})


class _LLM:
    def __init__(self, *answers: str | Exception) -> None:
        self._answers = list(answers)
        self.calls = 0

    async def complete(self, prompt: str) -> str:
        answer = self._answers[min(self.calls, len(self._answers) - 1)]
        self.calls += 1
        if isinstance(answer, Exception):
            raise answer
        return answer


async def _scene(llm: _LLM, rules: SceneRules | None = None) -> CoverScene | None:
    service = CoverPromptIdeasService(
        CoverIdeasPorts(
            llm=llm,
            render_prompt=lambda topic, _palette, _locale: topic,
            trace=lambda _user: nullcontext(),
        )
    )
    request = CoverIdeasRequest(
        topic="Agentes de IA", palette=None, locale=IdeaLocale.PT, user_id="u-1"
    )
    return await service.scene(request, rules or SceneRules(latest=(BLACK_JACKET,)))


class TestRotation:
    def test_nine_photos_take_three_covers(self) -> None:
        """Scenario: Every photo gets its turn."""
        library = tuple(uuid4() for _ in range(9))
        last_used: dict[UUID, datetime] = {}
        covers = []
        for turn in range(3):
            cover = rotate_photos(library, last_used)
            last_used.update(dict.fromkeys(cover, _START + timedelta(days=turn)))
            covers.append(cover)

        assert covers == [library[:3], library[3:6], library[6:]]

    def test_the_oldest_use_comes_first(self) -> None:
        """Scenario: The oldest use comes back first."""
        library = tuple(uuid4() for _ in range(5))
        last_used = {
            photo: _START - timedelta(days=age) for age, photo in enumerate(library)
        }

        assert rotate_photos(library, last_used) == (
            library[4],
            library[3],
            library[2],
        )

    def test_an_unused_photo_goes_before_a_used_one(self) -> None:
        """Scenario: Every photo gets its turn."""
        library = tuple(uuid4() for _ in range(4))
        last_used = dict.fromkeys(library[:3], _START)

        assert rotate_photos(library, last_used) == (
            library[3],
            library[0],
            library[1],
        )


class TestScene:
    async def test_the_first_different_scene_wins(self) -> None:
        """Scenario: A different scene."""
        llm = _LLM(
            _answer(
                _alike(wardrobe="jaqueta preta"),
                _alike(pose="sentado, digitando"),
                _alike(location="mesa de escritório"),
                MARKET,
            )
        )

        scene = await _scene(llm)

        assert scene is not None
        assert scene.wardrobe == "camisa de linho verde"
        assert llm.calls == 1
        assert scene.direction() == (
            "Camisa de linho verde numa feira livre, sacola de papel com robôs\n"
            "Clothes: camisa de linho verde\n"
            "Pose: caminhando com uma sacola\n"
            "Place: feira livre coberta\n"
            "Light: sol da manhã"
        )

    async def test_a_repeated_scene_is_asked_once_more(self) -> None:
        """Scenario: A different scene."""
        llm = _LLM(_answer(_alike(wardrobe="Jaqueta PRETA")), _answer(MARKET))

        assert await _scene(llm) is not None
        assert llm.calls == 2

    @pytest.mark.parametrize(
        "answer",
        [
            RuntimeError("down"),
            "not json",
            _answer(),
            _answer("a plain text idea, with no fields"),
            _answer(_alike(wardrobe="")),
            _answer({**MARKET, "light": None}),
            _answer(_alike(pose="p" * 200)),
            _answer(_alike(location="café <<<")),
            _answer(_alike(light="tom #ffaa00")),
            _answer(_alike(prompt="curto")),
        ],
    )
    async def test_no_usable_scene_gives_none(self, answer: str | Exception) -> None:
        """Scenario: The scene cannot be written."""
        llm = _LLM(answer)

        assert await _scene(llm) is None
        assert llm.calls == 2

    async def test_a_late_answer_gives_none(self) -> None:
        """Scenario: The scene cannot be written."""

        class _Slow:
            async def complete(self, prompt: str) -> str:
                await asyncio.sleep(30)
                return _answer(MARKET)

        service = CoverPromptIdeasService(
            CoverIdeasPorts(
                llm=_Slow(),
                render_prompt=lambda topic, _palette, _locale: topic,
                trace=lambda _user: nullcontext(),
                timeout_seconds=0.01,
            )
        )
        request = CoverIdeasRequest(
            topic="IA", palette=None, locale=IdeaLocale.PT, user_id="u-1"
        )

        assert await service.scene(request, SceneRules()) is None

    def test_a_bare_list_is_read_too(self) -> None:
        """Scenario: A different scene."""
        assert len(parse_scenes(json.dumps([MARKET, 7]))) == 1


class TestPerson:
    @pytest.mark.parametrize(
        "text",
        [
            "Homem de 45 anos numa rua",
            "Um jovem no metrô",
            "Retrato de um homem negro",
            "a white man on a rooftop",
            "Pele morena sob luz quente",
            "Corpo atlético, camiseta azul",
            "Traços asiáticos em close",
            "Pessoa alta caminhando",
            "Um homem muito forte na escada",
            "a tall man by the window",
            "Autor de cabelos grisalhos",
            "Rosto com barba em close",
            "Fulano caminhando na praça",
            "Retrato de SOBRENOME na escada",
        ],
    )
    def test_a_described_or_named_person_is_refused(self, text: str) -> None:
        """Scenario: The scene never describes the person."""
        assert describes_person(text, "Fulano de Sobrenome")

    @pytest.mark.parametrize(
        "text",
        [
            "Camisa branca e calça preta, céu negro",
            "Rua de um centro histórico, muro velho",
            "Caminhando de blazer azul com 3 livros",
        ],
    )
    def test_clothes_and_places_are_not_a_person(self, text: str) -> None:
        """Scenario: The scene never describes the person."""
        assert not describes_person(text, "Fulano de Sobrenome")

    @pytest.mark.parametrize("text", ["Jo na praça", "Retrato de Li"])
    def test_a_short_name_is_a_name_too(self, text: str) -> None:
        """Scenario: The scene never describes the person."""
        assert describes_person(text, "Jo de Li")
        assert not describes_person("Rua de pedra", "Jo de Li")

    async def test_a_brief_with_other_clothes_is_refused(self) -> None:
        """Scenario: A brief that dresses the person in something else is refused."""
        brief = "Jaqueta preta numa feira livre, sacola de papel com robôs"

        assert await _scene(_LLM(_answer(_alike(prompt=brief)))) is None

    async def test_the_check_reads_every_field(self) -> None:
        """Scenario: The scene never describes the person."""
        rules = SceneRules(owner_name="Fulano de Sobrenome")
        llm = _LLM(_answer(_alike(pose="Fulano caminhando")))

        assert await _scene(llm, rules) is None


class TestLooksAlike:
    @pytest.mark.parametrize(
        ("one", "other", "alike"),
        [
            ("jaqueta preta de couro", "Jaqueta preta", True),
            ("blazer", "blazer azul", True),
            ("café da manhã", "cafe", True),
            ("camisa de linho verde", "jaqueta preta de couro", False),
            ("caminhando na chuva", "sentado na escada", False),
            ("", "blazer", False),
        ],
    )
    def test_words_decide(self, one: str, other: str, alike: bool) -> None:
        """Scenario: A different scene."""
        assert looks_alike(one, other) is alike
        assert looks_alike(other, one) is alike
