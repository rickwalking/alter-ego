"""The eight slides of a company carousel that passes every check, in both languages."""

from __future__ import annotations

from rag_backend.application.services.carousel.types import SlideData

Copy = tuple[str, str]
Points = list[tuple[str, str, str]]


def _points(points: Points) -> list[dict[str, str]]:
    return [
        {"icon_name": icon, "title": title, "body": body}
        for icon, title, body in points
    ]


def _slide(number: int, kind: str, pt: Copy, en: Copy) -> SlideData:
    translation: dict[str, object] = {"heading": en[0], "body": en[1]}
    return SlideData(number, kind, *pt, translation_en=translation)


def _summary(slide: SlideData, pt: Points, en: Points) -> SlideData:
    slide.summary_points = _points(pt)
    slide.translation_en = {
        **(slide.translation_en or {}),
        "summary_points": _points(en),
    }
    return slide


def _shows(slide: SlideData, name: str) -> SlideData:
    slide.visual = {"object": name, "labels": [{"pt": "apólice", "en": "policy"}]}
    return slide


def _rule(slide: SlideData, article: str) -> SlideData:
    slide.citation = {"source_id": "S1", "label": f"Lei 15.040/2024, art. {article}"}
    return _shows(slide, "folder")


def company_slides() -> list[SlideData]:
    """A deck of the ``educational`` mode."""
    return [
        _slide(
            1,
            "intro",
            ("O nome no seu seguro ainda é o certo?", "Quem recebe está na apólice."),
            ("Is the name on your policy still right?", "The policy says who is paid."),
        ),
        _summary(
            _slide(
                2,
                "summary",
                ("O que esse nome decide", "São três efeitos previstos na lei."),
                ("What that name decides", "The law sets out three effects."),
            ),
            [
                ("eye", "Com um nome", "O valor vai para quem você escolheu."),
                ("target", "Sem um nome", "A lei divide o valor por você."),
                ("shield-check", "Com outro nome", "A seguradora precisa saber."),
            ],
            [
                ("eye", "With a name", "The money goes to the person you chose."),
                ("target", "Without a name", "The law splits the money for you."),
                ("shield-check", "With a new name", "The insurer has to be told."),
            ],
        ),
        _rule(
            _slide(
                3,
                "content",
                (
                    "Você escolhe quem recebe",
                    "A indicação é livre e pode mudar quando você quiser.",
                ),
                (
                    "You choose who is paid",
                    "The choice is free and it can change at any time.",
                ),
            ),
            "113",
        ),
        _rule(
            _slide(
                4,
                "content",
                (
                    "Sem nome, a lei divide",
                    "Metade fica com o cônjuge e o resto com os herdeiros.",
                ),
                (
                    "Without a name, the law decides",
                    "Half goes to the spouse and the rest to the heirs.",
                ),
            ),
            "115",
        ),
        _rule(
            _slide(
                5,
                "content",
                (
                    "O valor fica fora da herança",
                    "Ele também não paga as dívidas de quem morreu.",
                ),
                (
                    "The money is not inheritance",
                    "It does not pay the debts of the deceased either.",
                ),
            ),
            "116",
        ),
        _rule(
            _slide(
                6,
                "content",
                (
                    "Trocou o nome? Avise.",
                    "Sem aviso, vale o nome antigo que está na apólice.",
                ),
                (
                    "Changed the name? Tell them.",
                    "If not, the old name on the policy still counts.",
                ),
            ),
            "114",
        ),
        _summary(
            _slide(
                7,
                "summary",
                ("Confira o seu hoje", "Leva poucos minutos."),
                ("Check yours today", "It takes a few minutes."),
            ),
            [
                ("eye", "Ache a apólice", "Procure no aplicativo ou no e-mail."),
                ("target", "Leia o nome", "Veja se ele está completo."),
                ("shield-check", "Peça a troca", "Guarde a confirmação."),
            ],
            [
                ("eye", "Find the policy", "Look in the app or in your email."),
                ("target", "Read the name", "See whether it is complete."),
                ("shield-check", "Ask for the change", "Keep the confirmation."),
            ],
        ),
        _shows(
            _slide(
                8,
                "cta",
                ("Manda para essa pessoa", "Quem divide a casa precisa saber."),
                ("Send it to that person", "Whoever shares your home should know."),
            ),
            "label",
        ),
    ]


__all__ = ["company_slides"]
