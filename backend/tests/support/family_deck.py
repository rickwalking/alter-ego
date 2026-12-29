"""One carousel with a slide of every kind, to draw with a design family.

The texts are as short as a person writes them or as long as the pipeline allows, in
both languages.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from unittest.mock import patch
from uuid import UUID

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.application.services.carousel_template.families import reading
from rag_backend.domain.models import CarouselProject

PICTURE = "images/slide_{}.jpg"
FACE = "images/face.jpg"
LIMITS = {
    "cover": (72, 180),
    "table": (64,),
    "table_titles": (36,) * 4,
    "table_bodies": (90,) * 4,
    "text1": (64, 220),
    "text2": (64, 220),
    "text3": (64, 220),
    "steps": (64,),
    "steps_titles": (32,) * 4,
    "steps_bodies": (100,) * 4,
}
"""How long the pipeline lets each text be."""

_MORE = {"pt": " sem falta e sem pressa", "en": " with care and no rush"}
CHOSEN_NAME = f"{'a' * 32}.jpg"
CHOSEN = f"images/chosen/{CHOSEN_NAME}"
"""A picture a person chose in the editor."""

KINDS = 9
"""Cover, table, three texts, steps, numbers, quote and closing."""

Texts = dict[str, tuple[str, ...]]

SHORT: dict[str, Texts] = {
    "pt": {
        "cover": ("Bolo de fubá solou?", "Freguesa, aqui ninguém mais erra."),
        "table": ("Pra não solar",),
        "table_titles": ("Forno", "Ovos", "Fermento", "Porta"),
        "table_bodies": (
            "quente antes",
            "fora da geladeira",
            "por último",
            "só abre no fim",
        ),
        "text1": ("Medir no olho", "Uma colher a mais de fubá já pesa a massa."),
        "text2": ("Bater demais", "Misture só até a farinha sumir."),
        "text3": ("Forno frio", "Ligue o forno antes de separar os ovos."),
        "steps": ("Faça assim",),
        "steps_titles": ("Peneire", "Misture", "Asse", "Espere"),
        "steps_bodies": (
            "Fubá e farinha juntos.",
            "Líquidos primeiro.",
            "Quarenta minutos a 180.",
            "Dez minutos na forma.",
        ),
        "numbers": ("Quanto rende",),
        "values": ("12", "R$ 9", "40 min", "3x"),
        "labels": ("fatias", "de custo", "de forno", "na semana"),
        "quote": ("Quem ensinou", "Bolo bom é bolo sem pressa.", "Dona Zefa"),
        "closing": ("Qual foi o seu erro?",),
    },
    "en": {
        "cover": ("Did your cake sink?", "Nobody gets it wrong here again."),
        "table": ("Keep it tall",),
        "table_titles": ("Oven", "Eggs", "Yeast", "Door"),
        "table_bodies": ("hot first", "out of the fridge", "goes last", "stays shut"),
        "text1": ("Eyeballing it", "One spoon too many already weighs it down."),
        "text2": ("Overmixing", "Stop as soon as the flour is gone."),
        "text3": ("Cold oven", "Turn it on before you crack the eggs."),
        "steps": ("Do it like this",),
        "steps_titles": ("Sift", "Mix", "Bake", "Wait"),
        "steps_bodies": (
            "Cornmeal and flour together.",
            "Liquids first.",
            "Forty minutes at 180.",
            "Ten minutes in the tin.",
        ),
        "numbers": ("What you get",),
        "values": ("12", "$2", "40 min", "3x"),
        "labels": ("slices", "in cost", "in the oven", "a week"),
        "quote": ("Who taught me", "A good cake is never in a hurry.", "Dona Zefa"),
        "closing": ("What was your mistake?",),
    },
}

LONGEST: dict[str, Texts] = {
    "pt": {
        "cover": (
            "O dinheiro que você guardou perde valor todo dia sem ninguém te avisar",
            "A inflação come o que fica parado na conta. Veja quanto some em um ano, por "
            "que o banco não conta isso e o que dá para fazer ainda hoje com pouco "
            "dinheiro e sem susto nenhum.",
        ),
        "table": ("Quatro hábitos que protegem o seu dinheiro da inflação já",),
        "table_titles": (
            "Reserva de emergência separada mesmo",
            "Investimento automático todo mês já",
            "Responsabilidade com o parcelamento",
            "Comparação de preço antes da compra",
        ),
        "table_bodies": (
            "Guarde seis meses de gastos num lugar que rende todo dia e que você saca na hora.",
            "Programe a transferência para o dia do salário, antes de qualquer outra conta sua.",
            "Some todas as parcelas antes de aceitar mais uma, mesmo quando ela não tem juros.",
            "Anote quanto custava no mês passado; a memória sempre erra a favor do vendedor.",
        ),
        "text1": (
            "Deixar tudo na conta corrente é a escolha que mais custa caro",
            "O saldo parado não rende nada, e os preços seguem subindo. Em um ano com inflação "
            "de cinco por cento, cada mil reais compram o que novecentos e cinquenta compravam "
            "antes, e ninguém te manda um aviso disso.",
        ),
        "text2": (
            "A poupança rende menos do que a maioria das pessoas imagina",
            "Ela só paga no aniversário do depósito. Quem saca um dia antes perde o mês inteiro "
            "de rendimento, e em muitos anos o ganho ficou abaixo da inflação, o que quer dizer "
            "que o dinheiro cresceu e comprou menos.",
        ),
        "text3": (
            "Comprar parcelado sem somar as parcelas desorganiza o mês todo",
            "Cada parcela parece pequena sozinha. Juntas, elas ocupam o salário antes de ele cair "
            "na conta, e qualquer imprevisto vira cheque especial, que cobra em um mês o que a "
            "sua reserva levaria um ano para render.",
        ),
        "steps": ("Comece hoje mesmo com três contas simples no seu caderno já",),
        "steps_titles": (
            "Some os gastos fixos do mês atual",
            "Separe um valor para a reserva já",
            "Compare o rendimento do seu banco",
            "Revise o plano a cada três meses",
        ),
        "steps_bodies": (
            "Aluguel, luz, internet, transporte e mercado: tudo o que volta todo mês, sem esquecer nada.",
            "Dez por cento já resolve. Se for muito, comece com cinco e aumente quando o salário subir.",
            "Procure quanto por cento do CDI ele paga e quanto cobra de taxa para guardar o dinheiro.",
            "Os preços mudam, o salário muda, a família muda. Um plano parado também perde o valor.",
        ),
        "numbers": ("O que acontece com mil reais parados durante um ano inteiro",),
        "values": ("R$ 1.000", "R$ 952", "R$ 1.104", "12 meses"),
        "labels": (
            "guardados na conta corrente em janeiro",
            "é o poder de compra que sobra em dezembro",
            "é o que haveria num investimento simples",
            "é o tempo que essa comparação considera",
        ),
        "quote": (
            "O que diz quem estuda os preços no país há mais de vinte anos",
            "As pessoas percebem o aumento do café e do aluguel, mas quase nunca percebem que o "
            "dinheiro guardado também ficou menor. A perda não aparece no extrato, e é por isso "
            "que ela dura tantos anos.",
            "Maria Fernanda de Albuquerque, @mariafernandaeconomia",
        ),
        "closing": (
            "Qual desses hábitos você vai começar ainda esta semana? Conte aqui nos comentários",
        ),
    },
    "en": {
        "cover": (
            "The money you saved is worth a little less every day and no one says",
            "Inflation eats whatever sits still in your account. See how much is gone in a year, "
            "why your bank never brings it up, and what you can do about it today with very "
            "little money at hand.",
        ),
        "table": ("Four habits that protect your savings from inflation for good",),
        "table_titles": (
            "A separate emergency fund you trust",
            "Automatic investing on every payday",
            "Responsibility with every instalment",
            "Price comparisons before purchasing",
        ),
        "table_bodies": (
            "Keep six months of spending somewhere that pays daily and lets you withdraw at once.",
            "Schedule the transfer for the day you are paid, ahead of any other bill you may have.",
            "Add up every instalment before you accept another one, even when it is interest free.",
            "Write down what it cost last month; memory always errs on the side of the seller too.",
        ),
        "text1": (
            "Leaving it all in a checking account is the costliest choice",
            "An idle balance earns nothing while prices keep climbing. In a year with five percent "
            "inflation, every thousand buys what nine hundred and fifty used to buy, and nobody "
            "ever sends you a notice about any of it.",
        ),
        "text2": (
            "Savings accounts pay far less than most people would believe",
            "They only pay on the monthly anniversary of the deposit. Withdraw one day early and "
            "the whole month is lost, and in many years the gain stayed below inflation, which "
            "means the money grew and still bought less.",
        ),
        "text3": (
            "Buying in instalments without adding them up wrecks the month",
            "Each instalment looks small on its own. Together they take up the salary before it "
            "arrives, and any surprise turns into an overdraft, which charges in one month what "
            "your savings would take a year to earn.",
        ),
        "steps": ("Start today with three simple sums in a notebook you own now",),
        "steps_titles": (
            "Add up the fixed costs this month",
            "Set aside a sum for the fund now",
            "Compare what your own bank pays",
            "Review the plan every few months",
        ),
        "steps_bodies": (
            "Rent, power, internet, transport and groceries: all that comes back monthly, nothing left out.",
            "Ten percent is plenty. If that is too much, begin with five and raise it with your next raise.",
            "Look up the rate it pays on deposits and what it charges you for keeping the money in there.",
            "Prices change, salaries change, families change. A plan that stands still loses value as well.",
        ),
        "numbers": ("What happens to a thousand left idle for one whole long year",),
        "values": ("$1,000", "$952", "$1,104", "12 months"),
        "labels": (
            "left in a checking account in January",
            "is the buying power left by December",
            "is what a simple investment would hold",
            "is the time this comparison looks at",
        ),
        "quote": (
            "What someone who has studied prices for over twenty years says",
            "People notice when coffee and rent go up, but they almost never notice that the money "
            "they put away also got smaller. The loss does not show up on a statement, and that is "
            "why it can last for so many years.",
            "Maria Fernanda de Albuquerque, @mariafernandaeconomics",
        ),
        "closing": (
            "Which of these habits are you going to start this very week? Tell me in the comments",
        ),
    },
}


@dataclass(frozen=True)
class DeckCase:
    """Which texts, how many points in the lists, and what a person changed."""

    language: str = "pt"
    longest: bool = False
    points: int = 4
    pictures: bool = True
    list_body: bool = False
    look: Mapping[str, object] | None = None
    sizes: Sequence[Mapping[str, int]] | None = None


def _filled(text: str, limit: int, language: str) -> str:
    """``text`` with a few words more or less, exactly as long as it may be."""
    return (text + _MORE[language])[:limit].rstrip().ljust(limit, "a")


def _texts(case: DeckCase) -> Texts:
    if not case.longest:
        return SHORT[case.language]
    long = LONGEST[case.language]
    return long | {
        name: tuple(
            _filled(text, limit, case.language)
            for text, limit in zip(long[name], limits, strict=True)
        )
        for name, limits in LIMITS.items()
    }


def _list(titles: tuple[str, ...], bodies: tuple[str, ...]) -> list[dict[str, str]]:
    return [
        {"icon_name": "eye", "title": title, "body": body}
        for title, body in zip(titles, bodies, strict=True)
    ]


def family_deck(case: DeckCase) -> list[SlideData]:
    """The nine slides of ``case``."""
    texts = _texts(case)
    steps = _list(texts["steps_titles"], texts["steps_bodies"])[: case.points]
    table = _list(texts["table_titles"], texts["table_bodies"])[: case.points]
    stats = [
        {"value": value, "label": label}
        for value, label in zip(texts["values"], texts["labels"], strict=True)
    ][: case.points]
    heading, words, author = texts["quote"]
    said = texts["text1"][1] if case.list_body else ""
    deck = [
        SlideData(1, "intro", *texts["cover"]),
        SlideData(2, "summary", *texts["table"], said, summary_points=table),
        SlideData(3, "content", *texts["text1"]),
        SlideData(4, "content", *texts["text2"]),
        SlideData(5, "content", *texts["text3"]),
        SlideData(6, "content", *texts["steps"], said, features=steps),
        SlideData(7, "content", *texts["numbers"], "", stats=stats),
        SlideData(8, "content", heading, "", insight={"quote": words, "name": author}),
        SlideData(9, "cta", "", "", closing_line=texts["closing"][0]),
    ]
    sizes = case.sizes or [None] * len(deck)
    return [
        replace(
            slide,
            look=case.look,
            text_sizes=None if own is None else {case.language: dict(own)},
        )
        for slide, own in zip(deck, sizes, strict=True)
    ]


def family_project(name: str) -> CarouselProject:
    """A carousel drawn by the family ``name`` and signed by its creator."""
    return CarouselProject(
        id=UUID("00000000-0000-4000-8000-000000000792"),
        topic="Bolo de fubá",
        audience="Quem cozinha",
        niche="Culinária",
        title="Bolo de fubá",
        creator_name="Dona Célia",
        creator_handle="donacelia.bolos",
        creator_avatar_url=FACE,
        presentation_policy_version="hero_lower_third_v5",
        slide_count=KINDS,
        visual_template=name,
    )


def draw_family(name: str, case: DeckCase, *, editing: bool = False) -> str:
    """The page of the family ``name`` for ``case``."""
    project = replace(family_project(name), language=case.language)
    pictured = None if case.pictures else frozenset[int]()
    with patch.object(reading, "artwork_slide_numbers", return_value=pictured):
        return run_design(
            project,
            family_deck(case),
            template=CarouselTemplateBuilder(),
            language=case.language,
            editing=editing,
        )


__all__ = [
    "CHOSEN",
    "CHOSEN_NAME",
    "FACE",
    "KINDS",
    "LONGEST",
    "PICTURE",
    "SHORT",
    "DeckCase",
    "draw_family",
    "family_deck",
    "family_project",
]
