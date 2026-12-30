"""A text told again keeps its rules, in both languages.

Gherkin: tests/features/company_voice_ae0807.feature
"""

from __future__ import annotations

import pytest

from rag_backend.domain.constants.rule_kinds import RuleKind
from rag_backend.domain.constants.rule_words_en import RULE_WORDS_EN
from rag_backend.domain.constants.rule_words_pt import RULE_WORDS_PT
from rag_backend.domain.kept_facts import FactChanges
from rag_backend.domain.kept_rules import changed_rules

pytestmark = pytest.mark.unit

_BAN = (
    "Considere a análise de risco e a carência: Na substituição de contrato, a "
    "carência não pode ser convencionada."
)
_CHECK = (
    "Verifique a carência na substituição: Confira se a nova apólice prevê carência "
    "na substituição de contrato."
)

_SOFTENED_PT = [
    ("A nota não pode ser exigida.", "Confira se a nota é exigida."),
    ("A nota não pode ser exigida.", "A nota não é exigida."),
    ("A nota não pode ser exigida.", "A nota pode ser exigida."),
    ("É proibido exigir a nota.", "Evite pedir a nota."),
    ("É vedada a carência na troca.", "A troca costuma vir sem carência."),
    ("Ninguém pode exigir a nota.", "Pergunte se alguém exige a nota."),
    ("A lei proíbe a carência.", "A lei trata da carência."),
    ("O seguro não cobre suicídio.", "O seguro cobre suicídio."),
    ("A cláusula é nula.", "A cláusula é discutível."),
    ("Sem o aviso, o contrato segue.", "O aviso encerra o contrato."),
    ("O atraso pode suspender a cobertura.", "O atraso suspende a cobertura."),
    ("Em regra, a troca leva um mês.", "A troca leva um mês."),
    ("Normalmente a troca é grátis.", "A troca é grátis."),
    ("Metade vai ao cônjuge, se houver.", "Metade vai ao cônjuge."),
    ("Se você pagar, a cobertura volta.", "A cobertura volta com o pagamento."),
    ("Caso a loja recuse, procure o Procon.", "Procure o Procon."),
    ("A troca vale desde que haja nota.", "A troca vale com nota."),
    ("A renda é sua, salvo renúncia.", "A renda é sua."),
    ("Todos recebem, exceto quem desistiu.", "Todos recebem."),
    ("O prazo é de até 30 dias.", "O prazo é de 30 dias."),
    ("Espere no mínimo 5 dias.", "Espere 5 dias."),
    ("A loja só troca com nota.", "A loja troca com nota."),
    ("Você deve guardar a nota.", "Vale guardar a nota."),
    ("A loja tem de responder.", "A loja responde."),
    ("É obrigatório avisar.", "Avisar ajuda."),
    ("Você não precisa de advogado.", "Você precisa de advogado."),
    ("O segurado deve avisar.", "O segurado pode avisar."),
    ("A seguradora não pode, em regra, recusar.", "Em regra, a seguradora recusa."),
    ("Não se pode cobrar taxa.", "Veja se há taxa."),
    ("A nota pode ser exigida.", "A nota não pode ser exigida."),
    ("Isso só ocorre se houver culpa.", "Isso ocorre se houver culpa."),
    ("Ocorre só se houver culpa.", "Ocorre se houver culpa."),
    ("Todos recebem, fora quem desistiu.", "Todos recebem."),
    ("Veja o prazo se houver atraso.", "Veja o prazo em atraso."),
    ("A troca leva 30 dias, com pausas possíveis.", "A troca leva 30 dias e pausas."),
    ("A troca vale se houver nota.", "Pergunte na loja se há nota."),
    ("Algumas lojas cobram.", "As lojas cobram."),
    ("A loja pode não aceitar.", "A loja não pode aceitar."),
    ("A loja paga até R$ 5.000.", "A loja paga R$ 5.000."),
    ("A seguradora precisava devolver.", "A seguradora devolve."),
    ("A loja teria de aceitar.", "A loja aceita."),
    ("A loja podia recusar.", "A loja recusa."),
    ("Não pode entrar.", "Não poderia entrar."),
    ("A loja pode pedir a nota.", "Talvez a loja peça a nota."),
    ("A taxa vale quando o pagamento atrasa.", "A taxa vale."),
    ("Vale quando não há nota.", "Vale com nota."),
    ("Se a loja erra quando cobra, ela paga.", "A loja erra quando cobra e paga."),
    ("Não é herança\nVale para nenhum fim.", "Não é herança\nVale para tudo."),
    ("Você cancela se aprovado.", "Você cancela."),
    ("A cobertura volta se pagar a taxa.", "A cobertura volta com a taxa."),
    ("Verifique quando a apólice vencer.", "Verifique a apólice."),
    ("Nunca cobre danos.", "Não cobre danos."),
    ("Vale sempre.", "Vale."),
    ("A taxa é rara.", "A taxa é baixa."),
    ("É vetado divulgar dados.", "É possível divulgar dados."),
    ("O cliente está isento de pagar.", "O cliente paga."),
    ("A loja fica desobrigada de pagar.", "A loja paga."),
    ("Nem todos recebem.", "Ninguém recebe."),
    ("Não são todos os casos.", "Não é o caso."),
    ("Vale mesmo se houver atraso.", "Vale se houver atraso."),
    ("A cobertura para até que você pague.", "A cobertura para se você pagar."),
    ("A cláusula é nula.", "A cláusula não é comum."),
    ("O segurado perde a cobertura.", "A cobertura não muda."),
    ("É provável que haja taxa.", "Talvez haja taxa."),
    ("A loja raramente cobra.", "A loja não cobra."),
    ("A cláusula é ilegal.", "A cláusula é rara."),
    ("O prazo para enquanto durar a análise.", "O prazo para na análise."),
    ("Geralmente não há taxa.", "Não há taxa."),
]
_HARDENED_PT = [
    ("O plano cobre reparos.", "O plano cobre reparos garantidos."),
    ("O plano cobre reparos.", "A garantia cobre reparos."),
    ("A cobertura vale na troca.", "A cobertura sempre vale na troca."),
    ("O contrato prevê o reembolso.", "O contrato garante o reembolso."),
    ("A loja não cobra taxa.", "A loja nunca cobra taxa."),
    ("A multa sai da fatura.", "A multa sai automaticamente da fatura."),
]
_SAME_PT = [
    ("A nota não pode ser exigida.", "Ninguém pode exigir a nota."),
    ("A nota não pode ser exigida.", "É proibido exigir a nota."),
    ("Nenhuma loja pode exigir a nota.", "A loja **não pode** exigir a nota."),
    ("É vedada a carência.", "Não é permitida a carência."),
    ("A loja não pode exigir nenhum exame.", "A loja não pode exigir exame."),
    ("Não é necessário advogado.", "Você não precisa de advogado."),
    ("A nota é dispensada.", "Ninguém precisa da nota."),
    ("O contrato fica sem efeito.", "O contrato não tem mais efeito."),
    ("Em regra, a troca leva um mês.", "A troca geralmente leva um mês."),
    ("A loja pode pedir a nota.", "É permitido à loja pedir a nota."),
    ("Se houver filhos, eles dividem.", "Caso haja filhos, eles dividem."),
    ("A troca vale desde que haja nota.", "A troca vale se houver nota."),
    ("A renda é sua, salvo renúncia.", "A renda é sua, exceto se houver renúncia."),
    ("Você deve guardar a nota.", "Você precisa guardar a nota."),
    ("A loja é obrigada a responder.", "A loja tem de responder."),
    ("O prazo é de no máximo 30 dias.", "O prazo é de até 30 dias."),
    ("A loja somente troca com nota.", "A loja só troca com nota."),
    ("A nota nem sempre basta.", "Às vezes, a nota não basta."),
    ("A renda vai aos herdeiros.", "Quem herda recebe a renda."),
    ("Quem tem interesse garantido assina.", "Assina quem tem interesse garantido."),
    ("Confira se a nota chegou.", "Veja a data de chegada da nota."),
    ("Ajuda a identificar quando ela para.", "Mostra quando ela para."),
    ("Leve ao forno sem demora.", "Leve logo ao forno."),
    ("Observe se ele ainda faz bolhas.", "Olhe as bolhas."),
    ("Identifique na embalagem se é biológico.", "Leia o tipo na embalagem."),
    ("Veja antes de começar se há fermento.", "Separe o fermento."),
    ("Confira na apólice se há taxa.", "Procure a taxa na apólice."),
    ("O valor vira parte da herança.", "O valor entra na herança."),
    ("O registro permite ver a data.", "O registro ajuda a ver a data."),
    ("A loja pode trocar.", "O contrato permite a troca."),
    ("Cada exigência tem uma nota.", "Cada pedido tem uma nota."),
    ("A perda se aplica à taxa.", "A perda atinge a taxa."),
    ("O segurado perde a cobertura.", "O segurado fica sem cobertura."),
    ("O prazo se conta da recusa.", "O prazo começa na recusa."),
    ("Quando a loja erra, ela não cobra.", "Se a loja erra, ela não cobra."),
    ("A garantia dura um ano.", "Você tem um ano de garantia."),
]
_SOFTENED_EN = [
    ("The receipt cannot be required.", "Check whether the receipt is required."),
    ("The receipt cannot be required.", "The receipt is not required."),
    ("The store can\u2019t ask for it.", "The store can ask for it."),
    ("Nobody may ask for a test.", "Ask if a test is needed."),
    ("The law prohibits a waiting period.", "The law covers the waiting period."),
    ("The policy doesn't cover theft.", "The policy covers theft."),
    ("The delay may suspend cover.", "The delay suspends cover."),
    ("In general, it takes a month.", "It takes a month."),
    ("Half goes to the spouse, if any.", "Half goes to the spouse."),
    ("It is yours unless you waive it.", "It is yours."),
    ("Wait at least 5 days.", "Wait 5 days."),
    ("It takes up to 30 days.", "It takes 30 days."),
    ("Only the owner signs.", "The owner signs."),
    ("You must keep the receipt.", "You should keep the receipt."),
    ("The store has to answer.", "The store answers."),
    ("It must not be agreed.", "It should not be agreed."),
    ("The insurer won't pay.", "The insurer pays."),
    ("It is illegal to charge.", "Look at the charge."),
    ("It works if there is a receipt.", "Ask the store if there is a receipt."),
    ("The policy may not cover theft.", "The policy must not cover theft."),
    ("Some claims are not paid.", "No claims are paid."),
    ("You may not enter.", "You might not enter."),
    ("You can claim it.", "Maybe you claim it."),
    ("The fee applies when payment is late.", "The fee applies."),
    ("It never covers damage.", "It does not cover damage."),
    ("A receipt is unnecessary.", "A receipt is mandatory."),
    ("The customer is exempt from paying.", "The customer pays."),
    ("Not all customers qualify.", "No customers qualify."),
    ("It is paid even if you are late.", "It is paid if you are late."),
    ("A refund is unlikely.", "A refund is likely."),
    ("The clause is void.", "The clause is not common."),
    ("The refund is likely.", "The refund comes."),
    ("Hardly any store charges.", "Stores charge."),
    ("Time stops while they review it.", "Time stops in the review."),
]
_HARDENED_EN = [
    ("The plan covers repairs.", "A guarantee covers repairs."),
    ("Cover applies.", "Cover always applies."),
    ("The contract provides a refund.", "The contract guarantees a refund."),
    ("The store does not charge.", "The store never charges."),
    ("It pays the heirs.", "It ensures payment to the heirs."),
]
_SAME_EN = [
    ("The receipt cannot be required.", "No one can ask for the receipt."),
    ("The receipt cannot be required.", "Requiring the receipt is prohibited."),
    ("The store cannot ask.", "The store is <strong>not allowed</strong> to ask."),
    ("You don't need a lawyer.", "A lawyer is not required."),
    ("You are not required to pay.", "You do not need to pay."),
    ("It didn't cover theft.", "It excluded theft."),
    ("In general, it takes a month.", "It usually takes a month."),
    ("The delay may suspend cover.", "It is possible that the delay suspends cover."),
    ("It is yours unless you waive it.", "It is yours, except when you waive it."),
    ("Provided there is a receipt, it works.", "It works if there is a receipt."),
    ("You must keep it.", "You have to keep it."),
    ("It takes at most 30 days.", "It takes up to 30 days."),
    ("Buy a can in May.", "Buy one tin this month."),
    ("The guarantee lasts a year.", "You have a year of guarantee."),
    ("It is not always enough.", "Sometimes it is not enough."),
    ("The spouse gets half.", "Half goes to the spouse."),
]


def _changes(pair: tuple[str, str], locale: str) -> FactChanges:
    return changed_rules([pair[0]], [pair[1]], locale)


def test_the_ban_that_became_a_check_is_found() -> None:
    """Scenario: A ban that became a check is refused"""
    changes = _changes((_BAN, _CHECK), "pt")
    assert changes.lost == (f'"não pode" ({_BAN})',)
    assert changes.added == ()


@pytest.mark.parametrize("pair", _SOFTENED_PT)
def test_a_softer_rule_is_found(pair: tuple[str, str]) -> None:
    """Scenario: A softened or hardened rule is refused in both languages"""
    assert _changes(pair, "pt").lost


@pytest.mark.parametrize("pair", _SOFTENED_EN)
def test_a_softer_english_rule_is_found(pair: tuple[str, str]) -> None:
    """Scenario: A softened or hardened rule is refused in both languages"""
    assert _changes(pair, "en").lost


@pytest.mark.parametrize(
    ("pair", "locale"),
    [(pair, "pt") for pair in _HARDENED_PT] + [(pair, "en") for pair in _HARDENED_EN],
)
def test_a_new_promise_is_found(pair: tuple[str, str], locale: str) -> None:
    """Scenario: A softened or hardened rule is refused in both languages"""
    assert _changes(pair, locale).added
    assert not _changes((pair[1], pair[1]), locale)


@pytest.mark.parametrize(
    ("pair", "locale"),
    [(pair, "pt") for pair in _SAME_PT] + [(pair, "en") for pair in _SAME_EN],
)
def test_the_same_rule_in_other_words_passes(
    pair: tuple[str, str], locale: str
) -> None:
    """Scenario: The same rule in other plain words is accepted"""
    assert not _changes(pair, locale)


def test_a_rule_does_not_move_to_another_part() -> None:
    """Scenario: A softened or hardened rule is refused in both languages"""
    before = ["A loja troca.", "Taxa: não pode ser cobrada."]
    after = ["A loja não pode cobrar.", "Taxa: confira o valor."]
    assert changed_rules(before, after, "pt").lost
    assert changed_rules(before, after[:1], "pt").lost
    always = ["Always renew it.", "Look at the date."]
    moved = ["Renew it.", "Always look at the date."]
    assert changed_rules(always, moved, "en").added


def test_only_the_word_that_went_is_told() -> None:
    """Scenario: A ban that became a check is refused"""
    before = "A loja deve responder. O cliente precisa avisar."
    after = "A loja deve responder. O cliente avisa."
    assert _changes((before, after), "pt").lost == (
        '"precisa" (O cliente precisa avisar.)',
    )


@pytest.mark.parametrize("words", [RULE_WORDS_PT, RULE_WORDS_EN])
def test_every_kind_has_words_in_both_languages(
    words: tuple[tuple[RuleKind, tuple[str, ...]], ...],
) -> None:
    assert {kind for kind, _ in words} == set(RuleKind)
