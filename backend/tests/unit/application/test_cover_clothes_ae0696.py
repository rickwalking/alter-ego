"""The kinds of clothes a written cover scene may name.

Feature: Covers keep to the author's usual kinds of clothes
(tests/features/cover_clothes_ae0696.feature). The LLM is scripted.
"""

from __future__ import annotations

import json

import pytest

from rag_backend.application.services.carousel.cover_ideas_parsing import parse_ideas
from rag_backend.application.services.carousel.cover_scene_rules import (
    SceneRules,
    names_other_clothes,
    usual_wardrobe,
)
from tests.unit.application.test_cover_scene_ae0689 import (
    _LLM,
    MARKET,
    _alike,
    _answer,
    _scene,
)

_DRESS = _alike(
    wardrobe="Vestido de linho verde-sálvia",
    prompt="Vestido de linho verde-sálvia numa feira livre, sacola de papel",
)

_USUAL = [
    "Camisa de linho azul",
    "camiseta lisa cinza e calça jeans",
    "Polo verde de algodão",
    "suéter de tricô mostarda",
    "moletom com capuz grafite",
    "blusão de lã cinza",
    "sobrecamisa de sarja oliva sobre camiseta branca",
    "casaco de lã camelo",
    "capa de chuva amarela",
    "jaqueta jeans azul, calça preta",
    "jaqueta verde sobre camiseta preta",
    "camisa de linho e avental de lona",
    "camiseta branca e bermuda de sarja",
    "vestido com uma camisa de linho",
    "linen shirt in sage green",
    "plain t-shirt and shorts",
    "white dress shirt and jeans",
    "knit sweater",
    "indigo hoodie",
    "navy overshirt over a black t-shirt",
    "black t-shirt under a denim jacket",
    "yellow raincoat",
]
_OTHER = [
    "Vestido de linho verde-sálvia",
    "vestidos florais",
    "vestido com casaco bege",
    "vestido com camisa branca por baixo",
    "um vestido com camiseta",
    "vestido-camisa azul",
    "camisa branca e saia midi",
    "camiseta e minissaia jeans",
    "blusa de seda",
    "macacão jeans com camiseta",
    "camisa de uniforme azul",
    "terno cinza com camisa branca",
    "fantasia de robô com camiseta",
    "regata branca sob camisa aberta",
    "camisa aberta e sunga",
    "maiô azul e camisa aberta",
    "camiseta e shorts de banho",
    "jaleco sobre camisa azul",
    "colete sobre camisa",
    "sem camisa, calça jeans",
    "linen dress",
    "shirt dress in green",
    "shirtdress",
    "sundress and denim jacket",
    "white shirt and pleated skirt",
    "evening gown with a coat",
    "silk blouse",
    "chef uniform shirt",
    "robot costume and t-shirt",
    "swimsuit under a shirt",
    "shirt and swim trunks",
    "grey suit and white shirt",
]
_BLACK = [
    "jaqueta preta",
    "jaqueta jeans preta com camiseta",
    "jaqueta de couro preto",
    "Blazer de linho preto",
    "bomber em nylon preto",
    "black leather jacket",
    "black blazer over a shirt",
    "jacket in black",
]
_NO_GARMENT = ["linho verde-sálvia", "calça de moletom cinza", "sarongue azul", "jeans"]
_HARMLESS = [
    "Caminhando vestindo camisa azul",
    "Autor vestido com uma camisa de linho",
    "Sentado, vestido com suéter mostarda, lendo",
    "Em pé, vestido em uma camiseta lisa",
    "Vestido numa camisa azul, encostado no muro",
    "Pessoa vestida de linho claro, com camisa",
    "Dressed in a linen shirt",
    "An address plate on the wall, a wardrobe behind",
    "Crisp dress shirt and jeans by the window",
    "Robô de brinquedo que saia da caixa",
    "Um robô saia da tela do celular",
    "A luz não saia do rosto",
    "Avental de lona sobre a camisa na oficina",
    "Luz uniforme e fundo uniforme",
    "Soft uniform light, in uniform light tones",
    "Walking in a uniform grey corridor",
    "A light that suits the mood",
    "Sorriso terno, clima de fantasia",
    "Rindo como de costume",
    "Manhã de maio na praça",
    "The outskirts of town by a swimming pool",
    "Jaqueta verde-oliva, letreiro preto ao fundo",
]
_IN_A_BRIEF = [
    "Camisa de linho com saia longa na feira",
    "Uma saia da cor do muro e camisa",
    "Num vestido de verão pela praia",
    "Vestido com jaqueta jeans na rua",
    "Vestido com camiseta por baixo, na praia",
    "Camisa azul, usando uniforme de chef",
    "De terno e camisa no escritório",
    "Usando uma fantasia de robô",
    "Usando maiô na praia",
    "Walking in a flowing dress",
    "Standing in a chef uniform",
    "Wearing a grey suit on a rooftop",
    "Jaqueta de couro preta na chuva",
]


class TestWardrobe:
    @pytest.mark.parametrize("wardrobe", _USUAL)
    def test_usual_clothes_pass(self, wardrobe: str) -> None:
        """Scenario: A scene with other clothes gives way to the next idea."""
        assert usual_wardrobe(wardrobe)

    @pytest.mark.parametrize("wardrobe", _OTHER)
    def test_other_clothes_do_not(self, wardrobe: str) -> None:
        """Scenario: A scene with other clothes gives way to the next idea."""
        assert not usual_wardrobe(wardrobe)

    @pytest.mark.parametrize("wardrobe", _BLACK)
    def test_a_black_jacket_does_not(self, wardrobe: str) -> None:
        """Scenario: A black jacket is refused."""
        assert not usual_wardrobe(wardrobe)

    @pytest.mark.parametrize("wardrobe", _NO_GARMENT)
    def test_a_usual_garment_must_be_named(self, wardrobe: str) -> None:
        """Scenario: Clothes that name no usual garment are refused."""
        assert not usual_wardrobe(wardrobe)


class TestBrief:
    @pytest.mark.parametrize("text", _HARMLESS)
    def test_a_word_that_only_looks_like_a_garment_passes(self, text: str) -> None:
        """Scenario: Words that only look like a garment are accepted."""
        assert not names_other_clothes(text)

    @pytest.mark.parametrize("text", _IN_A_BRIEF)
    def test_other_clothes_are_found(self, text: str) -> None:
        """Scenario: The brief is checked too."""
        assert names_other_clothes(text)


class TestScene:
    async def test_the_next_idea_is_taken(self) -> None:
        """Scenario: A scene with other clothes gives way to the next idea."""
        llm = _LLM(_answer(_DRESS, MARKET))

        scene = await _scene(llm, SceneRules())

        assert scene is not None
        assert scene.wardrobe == MARKET["wardrobe"]
        assert llm.calls == 1

    @pytest.mark.parametrize(
        "change",
        [
            {"prompt": "Camisa de linho verde e saia longa numa feira livre"},
            {"pose": "segurando a barra da saia"},
        ],
    )
    async def test_the_brief_and_the_pose_are_read(
        self, change: dict[str, str]
    ) -> None:
        """Scenario: The brief is checked too."""
        assert await _scene(_LLM(_answer(_alike(**change))), SceneRules()) is None

    async def test_only_other_clothes_give_no_scene(self) -> None:
        """Scenario: No idea has usual clothes."""
        llm = _LLM(_answer(_DRESS, _DRESS))

        assert await _scene(llm, SceneRules()) is None
        assert llm.calls == 2


def test_more_ideas_drops_other_clothes() -> None:
    """Scenario: "Mais ideias" drops other clothes."""
    kept = "Camisa azul numa livraria, luz de janela"
    ideas = [
        _DRESS,
        {"wardrobe": "vestido", "prompt": "Retrato numa praça ao pôr do sol"},
        "Um vestido longo na praia ao amanhecer",
        {"wardrobe": "camisa azul", "prompt": kept},
        "Retrato numa escada, luz de fim de tarde",
    ]

    assert parse_ideas(json.dumps({"ideas": ideas})) == [
        kept,
        "Retrato numa escada, luz de fim de tarde",
    ]
