"""What the shared drawings show, and which words choose them.

Gherkin: tests/features/o_vale_acende_ae0821.feature
"""

from __future__ import annotations

import re
from itertools import chain
from pathlib import Path

import pytest

from rag_backend.application.services.carousel_template.families.scenery import pieces
from rag_backend.application.services.carousel_template.families.scenery.choice import (
    Weather,
    scene_of,
    sills_of,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Building,
    Far,
    Sill,
    Stand,
    Street,
    drawn,
    placed,
)
from rag_backend.application.services.carousel_template.families.scenery.sky import (
    SLIDE,
    Air,
    Busy,
    rain,
    stars,
    wind,
)
from rag_backend.application.services.carousel_template.families.scenery.subject_words import (
    WORLD_BUILDINGS,
    World,
)

_FOLDER = Path(pieces.__file__).parent
_EVERY = [*Building, *Street, *Sill, *Far]
_CLEAR = Weather()
_AT = re.compile(r"translate\((-?\d+) (-?\d+)\)")
_RAIN = (
    "Chuva forte na rua: e o seguro da sua casa?",
    "Queda de raio e vendaval: confira a cobertura",
    "Alagamento precisa ser contratado",
    "Salve o post antes da próxima chuva",
)


# Scenario: Every drawing of the set can be drawn
@pytest.mark.parametrize("piece", _EVERY)
def test_every_piece_has_a_drawing_in_the_five_colors(piece: pieces.Piece) -> None:
    found = drawn(piece)
    assert found.width >= 40
    assert found.height >= 40
    assert not re.search(
        r"fill=\"[^n]|stroke=|style=|#[0-9a-f]{3}|gradient|<image", found.inner
    )


# Scenario: Every drawing of the set can be drawn
def test_the_set_is_closed() -> None:
    files = {f"{each.parent.name}/{each.stem}" for each in _FOLDER.glob("*/*.svg")}
    assert files == {each.value for each in _EVERY}
    assert len({drawn(each).inner for each in _EVERY}) == len(_EVERY)


# Scenario: Every drawing of the set can be drawn
def test_a_file_that_is_no_drawing_is_named(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "far").mkdir()
    (tmp_path / "far/one.svg").write_text("<p>nothing</p>", encoding="utf-8")
    monkeypatch.setattr(pieces, "_HERE", tmp_path)
    with pytest.raises(ValueError, match=r"one\.svg"):
        drawn.__wrapped__(Far.HOUSE)


# Scenario: More windows are lit on every slide
def test_the_windows_light_up_one_after_the_other() -> None:
    house = drawn(Building.OFFICE)
    lit = [house.lit(share).count('class="lit glass') for share in (0, 0.5, 1)]
    assert lit[0] == 0
    assert lit[0] < lit[1] < lit[2] == house.windows


# Scenario: Every drawing of the set can be drawn
def test_a_piece_stands_on_its_foot() -> None:
    house = drawn(Building.COTTAGE)
    usual = placed(Building.COTTAGE, Stand(100, 1000, 0.5))
    turned = placed(Building.COTTAGE, Stand(100, 1000, 0.5, flipped=True))
    top = f"{1000 - house.height / 2:.0f}"
    assert _AT.findall(usual) == [("100", top)]
    assert _AT.findall(turned) == [(f"{100 + house.width / 2:.0f}", top)]
    assert "scale(-0.500 0.500)" in turned
    assert ' on"' in placed(Sill.CAT, Stand(0, 0, lights=1))
    assert ' on"' not in placed(Sill.CAT, Stand(0, 0))


# Scenario: The words choose the drawing
@pytest.mark.parametrize(
    ("texts", "expected"),
    [
        (("Por que o pão fica duro?", "O forno e a farinha"), Building.BAKERY),
        (("Dor nas costas: quando ir à consulta?", "O médico"), Building.CLINIC),
        (("O contrato pode ser discutido", "A lei e o juiz"), Building.COURT),
        (("Um modelo de IA aberto", "O código e o software"), Building.OBSERVATORY),
    ],
)
def test_a_subject_has_its_buildings(
    texts: tuple[str, ...], expected: Building
) -> None:
    scene = scene_of(texts, 1)
    assert scene.building is expected
    assert scene.weather == _CLEAR
    assert scene_of(list(texts), 1) == scene


# Scenario: A subject without a place shows homes
@pytest.mark.parametrize("texts", [("Três perguntas difíceis", "Pense nisso"), ("",)])
def test_homes_are_what_is_left(texts: tuple[str, ...]) -> None:
    for number in range(1, len(texts) + 1):
        scene = scene_of(texts, number)
        assert scene.building in WORLD_BUILDINGS[World.HOME]
        assert scene.weather == _CLEAR


# Scenario: The words choose the drawing
def test_neighbours_are_two_and_houses_take_turns() -> None:
    texts = ("Três perguntas difíceis",) * 6
    scenes = [scene_of(texts, number) for number in range(1, 7)]
    assert all(each.building != each.beside for each in scenes)
    assert len({each.building for each in scenes}) >= 4
    assert all(len(set(each.things)) == 2 for each in scenes)


# Scenario: It rains only when the text is about weather
def test_the_weather_follows_the_texts() -> None:
    first, second, third, last = (scene_of(_RAIN, at).weather for at in range(1, 5))
    assert first == Weather(rain=True)
    assert second == Weather(rain=True, bolt=True, wind=True)
    assert third == Weather(rain=True, flood=True)
    assert last == _CLEAR
    assert scene_of(_RAIN, 3).things[0] is Street.BOAT


# Scenario: It rains only when the text is about weather
@pytest.mark.parametrize(
    "text",
    [
        "Faça uma chuva de ideias com o time",
        "Uma enxurrada de mensagens no grupo",
        "O raio de ação da empresa",
    ],
)
def test_a_way_of_speaking_is_no_weather(text: str) -> None:
    assert scene_of((text, text, "Fim"), 1).weather == _CLEAR


# Scenario: Every point has its own window
def test_every_point_has_another_thing_in_its_window() -> None:
    points = ["Leia o contrato", "Leia o livro", "Tome um café", "Pense nisso"]
    chosen = sills_of(points)
    assert len(set(chosen)) == len(points)
    assert chosen == sills_of(points)
    assert Sill.CUP in chosen
    assert len(sills_of(["Pense nisso"] * 14)) == 14


# Scenario: Every drawing of the set can be drawn
def test_the_sky_stays_in_its_room() -> None:
    for sky in (rain, stars):
        page = sky(Air(0, 300, 900))
        assert page
        tops = [int(y) for y in re.findall(r"(?:translate\(|M)-?\d+ (\d+)", page)]
        assert min(tops) >= 300
        assert max(tops) <= 900
        assert sky(Air(0, 300, 310)) == ""
        assert sky(Air(0, 300, 900), (Busy(-99, 2_000),)) == ""
    assert wind(Air(0, 300, 420)) == ""
    assert wind(Air(0, 300, 700))


# Scenario: One valley goes through all slides
def test_a_star_on_an_edge_is_on_both_slides() -> None:
    def across(start: int) -> set[tuple[int, int]]:
        found = _AT.findall(stars(Air(start, 0, 1_300)))
        return {(int(x) + start, int(y)) for x, y in found}

    parts = [across(at * SLIDE) for at in range(3)]
    near = {
        (x, y) for x, y in chain(*parts) if any(abs(x - at) < 20 for at in (1080, 2160))
    }
    assert all(sum((x, y) in part for part in parts) == 2 for x, y in near)
