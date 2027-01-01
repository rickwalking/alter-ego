"""A company's carousel as the design families draw it.

Gherkin: tests/features/company_slide_designs_ae0805.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.api.routes.carousels.slide_editor_support import _signature
from rag_backend.application.services.carousel.final_review_scores import _drawn_words
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families import brand
from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
    drawn_colors,
)
from rag_backend.application.services.carousel_template.families.signing import logo
from rag_backend.application.services.carousel_template.identity import SlideIdentity
from rag_backend.application.services.carousel_template.prompts import (
    project_prompts,
)
from rag_backend.application.services.carousel_template.readable_color import (
    contrast_of,
)
from rag_backend.application.services.carousel_template.theme_mode import (
    relative_luminance,
)
from rag_backend.modules.business_profile import BusinessProfile, new_studio_key
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.company_families import (
    LONG_NAME,
    MARK_FILE,
    PALETTES,
    company_profile,
    company_project,
    draw_company,
    with_notice,
)
from tests.support.family_deck import FACE, DeckCase, draw_family, family_project
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.studio_company import ANSWERS

every_family = pytest.mark.parametrize("family", FAMILIES)
every_language = pytest.mark.parametrize("language", ["pt", "en"])
_NOTICE = {
    "pt": "Conteúdo educativo. Vale o que está na sua apólice.",
    "en": "Educational content. Your policy terms prevail.",
}
_SLIDE = '<div class="ig-slide-inner"'
_OWNER = ("Pedro", "pedromarins", "pedro-avatar")


@pytest.fixture(autouse=True)
def _served(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _last(page: str) -> str:
    return page.rsplit(_SLIDE, 1)[1]


def _overrides(page: str) -> dict[str, str]:
    """The variables the page ends its rules with."""
    rule = page.split("</style>", 1)[0].rsplit(".ig-slide-inner{", 1)[1]
    return dict(each.split(":") for each in rule.rstrip("}").split(";"))


# Scenario: The company's colours
@every_family
@pytest.mark.parametrize("colors", PALETTES)
def test_every_color_is_the_companys(family: str, colors: str) -> None:
    project = company_project(family, company_profile(colors))
    given = _overrides(draw_company(project, DeckCase()))
    drawn = drawn_colors(FAMILIES[family], project)
    assert set(drawn) == {each for each in given.values() if each.startswith("#")}
    assert not set(drawn) & set(FAMILIES[family].palette)
    declared = set(re.findall(r"(--[\w-]+):#", FAMILIES[family].css))
    assert declared == {name for name, value in given.items() if value[0] == "#"}


# Scenario: The company's colours
@pytest.mark.parametrize("colors", PALETTES)
def test_letters_and_grounds_are_apart(colors: str) -> None:
    profile = company_profile(colors)
    own = brand.brand_from(profile.visual.palette.values())
    tones = {name: dict(each.tones(own)) for name, each in FAMILIES.items()}
    cartaz, parede = tones["cartaz_de_feira"], tones["parede_de_numeros"]
    filme, vale = tones["legenda_de_filme"], tones["o_vale_acende"]
    eco = tones["eco"]
    text = [
        (cartaz["--ink"], cartaz["--y"]),
        (cartaz["--cream"], cartaz["--r"]),
        (cartaz["--cream"], cartaz["--g"]),
        (cartaz["--y"], cartaz["--g"]),
        (cartaz["--cream"], cartaz["--ink"]),
        (parede["--mint"], parede["--green"]),
        (parede["--cream"], parede["--green"]),
        (parede["--ink"], parede["--hot"]),
        (parede["--ink"], parede["--mint"]),
        (filme["--cream"], filme["--dark"]),
        (filme["--yellow"], filme["--dark"]),
        (filme["--yellow"], "#3e3d3c"),
        (filme["--cream"], "#3e3d3c"),
        (vale["--on-sun"], vale["--sun"]),
        (vale["--on-paper"], vale["--paper"]),
        (vale["--paper"], vale["--night"]),
        (vale["--paper"], vale["--deep"]),
        (vale["--glow"], vale["--night"]),
        (vale["--glow"], vale["--deep"]),
        (eco["--ink"], eco["--sky"]),
        (eco["--sky"], eco["--hill"]),
        (eco["--sky"], eco["--night"]),
        (eco["--cream"], eco["--hill"]),
        (eco["--cream"], eco["--night"]),
    ]
    large = [
        (cartaz["--r"], cartaz["--y"]),
        (parede["--hot"], parede["--green"]),
    ]
    assert min(contrast_of(*pair) for pair in text) >= 4.5
    assert min(contrast_of(*pair) for pair in large) >= 3


# Scenario: The company's colours
def test_colors_are_picked_by_what_they_look_like() -> None:
    own = brand.brand_from(company_profile("coral").visual.palette.values())
    assert own.deep == "#12332b"
    assert own.bright == "#f2c53d"
    assert own.strong == own.accent == "#f2755c"
    assert own.pale == "#bcdceb"
    assert own.paper == "#fcfdf8"


# Scenario: The company's colours
def test_two_colors_of_one_hue_do_not_turn_brown() -> None:
    own = brand.brand_from(company_profile("navy").visual.palette.values())
    assert own.accent == "#ff7a00"
    red, _, blue = bytes.fromhex(own.strong[1:])
    assert blue > 2 * red


# Scenario: The company's colours
@pytest.mark.parametrize("color", ["#e30613", "#000000", "#ffffff"])
def test_one_color_is_enough(color: str) -> None:
    own = brand.brand_from([color])
    for family in FAMILIES.values():
        assert len(set(family.tones(own).values())) >= 3


# Scenario: The company's colours
def test_a_color_moves_only_as_far_as_it_needs() -> None:
    assert brand.darker("#101010", 0.5) == "#101010"
    assert brand.lighter("#fafafa", 0.5) == "#fafafa"
    assert 0.45 < relative_luminance(brand.darker("#ffffff", 0.5)) <= 0.5
    assert brand.moved("#808080", brand.WHITE, lambda _color: False) == brand.WHITE


# Scenario: The personal studio keeps the family's own colours
@every_family
def test_the_personal_studio_keeps_the_familys_colors(family: str) -> None:
    page = draw_family(family, DeckCase())
    assert f"{FAMILIES[family].css}</style>" in page
    assert drawn_colors(FAMILIES[family], family_project(family)) == (
        FAMILIES[family].palette
    )
    assert 'class="source notice"' not in page
    assert "closing-avatar logo" not in page


# Scenario: Nothing of the owner on a company's slides
@every_family
@every_language
def test_the_company_signs_and_nobody_else(family: str, language: str) -> None:
    project = company_project(family, company_profile())
    page = draw_company(project, DeckCase(language))
    assert not [each for each in _OWNER if each.lower() in page.lower()]
    last = _last(page)
    assert "Seguros (teste)" in last
    assert "@segurosteste.demo" in last
    assert last.count("<img") == 1
    assert f'src="{MARK_FILE}"' in last
    assert MARK_FILE not in page.removesuffix(last)


# Scenario: The logo is shown whole
@every_family
def test_a_logo_is_whole_and_a_face_is_cut(family: str) -> None:
    page = draw_company(company_project(family, company_profile()), DeckCase())
    assert 'style="object-fit:contain"' in _last(page)
    assert "clip-path" not in _last(page)
    person = company_profile(voice_mode="personal")
    page = draw_company(company_project(family, person), DeckCase())
    assert "object-fit:contain" not in _last(page)
    assert f'src="{MARK_FILE}"' in _last(page)


# Scenario: A company without a logo and with a long name
@every_family
def test_a_missing_logo_leaves_nothing(family: str) -> None:
    profile = company_profile(avatar_asset=None, creator_name=LONG_NAME)
    last = _last(draw_company(company_project(family, profile), DeckCase()))
    assert LONG_NAME in last
    assert "white-space:normal" in last
    assert "<img" not in last
    assert "closing-avatar" not in last
    assert logo(SlideIdentity("", "", None, None), None) == ""


# Scenario: The notice a company must show
@every_family
@every_language
def test_the_notice_closes_the_deck(family: str, language: str) -> None:
    project = company_project(family, company_profile())
    page = draw_company(project, DeckCase(language))
    assert page.count(_NOTICE[language]) == 1
    assert _NOTICE[language] in _last(page)


# Scenario: The notice a company must show
@every_family
def test_a_source_on_the_last_slide_stands_with_the_notice(family: str) -> None:
    last = SlideData(
        1, "cta", "", "", citation={"source_id": "S1", "label": "Lei 15.040/2024"}
    )
    template = CarouselTemplateBuilder()

    def drawn(profile: BusinessProfile) -> str:
        project = company_project(family, profile)
        return run_design(project, [last], template=template, language="pt")

    profile = company_profile()
    assert f"Lei 15.040/2024 · {_NOTICE['pt']}" in drawn(profile)
    data = profile.model_copy(
        update={"gates": profile.gates.model_copy(update={"footer_disclaimer": None})}
    )
    assert ">Lei 15.040/2024</p>" in drawn(data)
    personal = family_project(family)
    assert "Lei 15.040/2024" not in run_design(personal, [last], template=template)


# Scenario: The source of a claim
@every_family
def test_a_claim_names_its_source(family: str) -> None:
    slides = [
        SlideData(1, "intro", "A", "B"),
        SlideData(
            2, "content", "C", "D", citation={"source_id": "S1", "label": "Susep, 2025"}
        ),
    ]
    project = company_project(family, company_profile())
    page = run_design(project, slides, template=CarouselTemplateBuilder())
    assert page.count("Fonte: Susep, 2025") == 1


# Scenario: No photo of the owner on the cover
@every_family
def test_the_cover_never_has_the_owners_photo(family: str) -> None:
    profile = company_profile()
    project = company_project(family, profile, content_mode="pov")
    page = draw_company(project, DeckCase())
    assert "<img" not in page.removesuffix(_last(page))


# Scenario: Any profile will do
@every_family
def test_a_company_nobody_has_heard_of(
    family: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = "c-padaria-da-esquina"
    serve_companies(monkeypatch, f"{TEST_COMPANY},{key}")
    data = company_profile("navy", creator_name="Padaria da Esquina").model_dump()
    profile = BusinessProfile.model_validate(data | {"key": key})
    page = draw_company(company_project(family, profile), DeckCase())
    assert "Padaria da Esquina" in _last(page)
    assert "#10244f" not in FAMILIES[family].css


# Scenario: A company without a choice keeps its own design
def test_without_a_choice_the_usual_design_draws() -> None:
    project = company_project(None, company_profile())
    page = draw_company(project, DeckCase())
    assert "data-etiqueta-slide" in page
    assert "data-family" not in page


# Scenario: The editor of a company's carousel
@every_family
def test_the_site_can_be_signed_where_it_is_drawn(family: str) -> None:
    profile = company_profile()
    assert _signature(company_project(family, profile)).website == ""
    assert _signature(company_project(None, profile)).website is None


# Scenario: The editor of a company's carousel
@every_family
def test_every_slide_but_the_last_takes_a_photo(family: str) -> None:
    project = company_project(family, company_profile())
    page = draw_company(project, DeckCase())
    assert page.count(" data-art ") == page.count(_SLIDE) - 1
    assert " data-art " not in _last(page)
    assert " data-art " not in draw_family(family, DeckCase())


# Scenario: The editor of a company's carousel
@every_family
@pytest.mark.parametrize("source", ["picture", "flat", "gradient"])
def test_a_photo_taken_back_leaves_no_broken_picture(family: str, source: str) -> None:
    project = company_project(family, company_profile())
    case = DeckCase(look={"backdrop": {"source": source}})
    page = draw_company(project, case)
    assert "images/slide_" not in page
    assert ("data:image/gif" in page) is (source != "picture")


# Scenario: A text a person adds
@every_family
def test_an_added_text_has_the_familys_font(family: str) -> None:
    drawn = FAMILIES[family]
    rule = f'.added-item{{font-family:"{drawn.fonts[-1]}"'
    cover = SlideData(1, "intro", "Capa", "Texto", added=[{"title": "Leia até o fim"}])
    bare = SlideData(1, "intro", "Capa", "Texto")
    pages = [
        run_design(
            company_project(family, company_profile()),
            [slide],
            template=CarouselTemplateBuilder(),
            language="pt",
        )
        for slide in (cover, bare)
    ]
    assert "Leia até o fim" in pages[0]
    assert [rule in page for page in pages] == [True, False]


# Scenario: The plan asks for no objects
@every_family
def test_the_plan_has_no_objects(family: str) -> None:
    profile = company_profile()
    assert project_prompts(company_project(None, profile)).draws_objects
    assert not project_prompts(company_project(family, profile)).draws_objects


def _record(number: int, kind: str, **texts: object) -> dict[str, object]:
    return {
        "slide_index": number,
        "slide_type": kind,
        "presentation_pt": texts,
        "visual": {"object": "tags", "labels": [{"pt": "solto", "en": "loose"}]},
    }


# Scenario: What is judged is what is drawn
@every_family
def test_the_drawn_words_are_judged(family: str) -> None:
    points = [{"title": "Um", "body": "dois", "icon_name": "eye"}]
    records = [
        _record(1, "intro", heading="Capa", body="Texto"),
        _record(2, "content", heading="Lista", body="", features=points),
        _record(3, "content", heading="Fala", insight={"quote": "Eu", "name": "Ana"}),
        _record(4, "cta", heading="Não aparece"),
    ]
    project = replace(company_project(family, company_profile()), cta_goal="send")
    found = {
        number: (slide.words, slide.points)
        for number, slide in _drawn_words(project, records).items()
    }
    assert found == {
        1: (("Capa", "Texto"), 0),
        2: (("Lista", "Um", "dois"), 1),
        3: (("Fala", "Eu", "Ana"), 0),
        4: (("Manda para essa pessoa.",), 0),
    }
    usual = _drawn_words(company_project(None, company_profile()), records)
    assert "solto" in str(usual)


# Scenario: The notice a company must show
@every_family
def test_a_long_notice_takes_more_room(family: str) -> None:
    text = "Este conteúdo não substitui o seu contrato. " * 5
    profile = with_notice(company_profile(), text.strip())
    last = _last(draw_company(company_project(family, profile), DeckCase()))
    (top,) = re.findall(r'class="strip" d="M0 (\d+)', last)
    assert int(top) < 1350 - 54 - 36
    assert FACE not in last


# Scenario: A company made in the studio
@every_family
@pytest.mark.parametrize("handle", [None, "@padaria.do.ze"])
def test_a_company_made_in_the_studio(family: str, handle: str | None) -> None:
    key = new_studio_key()
    answers = StudioAnswers.model_validate({**ANSWERS, "handle": handle})
    project = company_project(family, studio_profile(key, answers))
    page = draw_company(project, DeckCase())
    last = _last(page)
    assert answers.name in last
    assert (str(ANSWERS["handle"]) in last) is (handle is not None)
    assert key not in page
    assert not [each for each in _OWNER if each.lower() in page.lower()]
    assert not set(drawn_colors(FAMILIES[family], project)) & set(
        FAMILIES[family].palette
    )
