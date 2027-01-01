"""The words that are never echoed, and those that turn round what a sentence says.

They are kept by language: the Portuguese "no" is not the English one.
"""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.constants import LANGUAGE_EN

Words = frozenset[str]


def _set(words: str) -> Words:
    return frozenset(words.split())


@dataclass(frozen=True)
class Speech:
    """What has to be known of a language, all without accents.

    ``common`` says nothing on its own. ``turners`` say the opposite of what follows
    them, or warn of it. ``limits`` say when something holds: without them it would be
    said of everything. ``quiet`` is what nobody wants to hear repeated aloud.
    ``endings`` put an end to a rule, ``rules`` is what they leave without effect, and
    ``doubts`` make such an end uncertain, partial or a matter of whom.
    """

    common: Words
    turners: Words
    limits: Words
    quiet: Words
    endings: Words
    rules: Words
    doubts: Words
    articles: Words


_PORTUGUESE = Speech(
    common=_set(
        """
        abre abrir acaba acha achar acontece agora ainda ajuda ajudar algo alguem algum
        alguma algumas alguns alem ali ante antes apos aprenda aquela aquelas aquele
        aqueles aqui assim ate basta bastante bem boa boas bom bons busca cada caso
        casos
        cedo certa certo chega chegar chegou coisa coisas com comeca comecam comecar
        comece comecou como confira conhece conheca consegue contra conta contam contar
        costuma cuja cujo custa cuida cuidar decide decidir dela delas dele deles demais
        dentro depois descubra desde dessa desse desta deste deve devem dever diante
        disso disto dizem dizer ela elas ele eles embora encontra enquanto entao entenda
        entende entender entra entrar entre era eram escolhe escolher escolha essa essas
        esse esses esta estao estar estas estava este estes estou evita existe existem
        explica explicar facil falta faltam faz fazem fazer feita feito fica ficam ficar
        ficou foi fora foram gente grande grandes hoje importa indica isso isto jeito
        junto lado lembra lembrar lembre leva levam levar lhe logo longe lugar maior
        maiores mais mal mesma mesmas mesmo mesmos meu minha mostra mostram mostrar muda
        mudam mudar mudou muita muitas muito muitos nada naquela naquele nela nele nessa
        nesse nesta neste ninguem nisso nossa nosso nova novas novo novos numa olha
        olhar
        olhe onde ontem outra outras outro outros para parece parecem parte passa passam
        passar passou pede pedir pega pegar pela pelas pelo pelos pensa pensar pequena
        pequeno perto pode podem poder pois por porque possivel posso pouca pouco poucos
        pra pras precisa precisam precisar primeira primeiro pro problema problemas
        procura proprio proximo
        qual quais qualquer quando quanta quanto quantos quase quem quer querem querer
        sabe sabem saber saiba saiu sai sao segue seguir segundo seja sejam sempre sendo
        ser sera serao serve servem servir seu seus sido sim sobre sua suas talvez
        tambem
        tanta tanto tantos tem temos tenha tenho tenta tentar ter tera termina teu teve
        tinha tipo toda todas todo todos trata tratar traz trazer tudo ultima ultimo uma
        umas uns usa usam usar use vai vale valem valer valeu vao veja vem ver vez vezes
        vira virar virou voce voces volta voltar vou
        """
    ),
    turners=_set(
        """
        nao nem nunca jamais sem nenhum nenhuma nada ninguem tampouco evite evitar evita
        pare parar proibido proibida proibe impede impedir cuidado longe mito mitos
        mentira falso falsa golpe menos fim acabou acaba perde perder perdeu deixe
        deixou
        zero contra dificil impossivel erro errado errada
        """
    ),
    limits=_set(
        """
        se so somente apenas exceto salvo desde caso quando mas porem contudo talvez
        quase ou menos ate poderia deveria embora enquanto a-nao-ser
        """
    ),
    quiet=_set(
        """
        morte mortes morrer morreu morto morta mortos obito obitos luto suicidio cancer
        tumor doenca doencas acidente acidentes tragedia vitima vitimas abuso estupro
        violencia assassinato guerra guerras enterro funeral aborto
        """
    ),
    endings=_set("revoga revogou derruba derrubou anula anulou extingue extinguiu"),
    rules=_set(
        """
        art arts artigo artigos lei leis regra regras norma normas decreto decretos
        portaria portarias clausula clausulas resolucao resolucoes
        """
    ),
    doubts=_set(
        """
        que para vai vao quer querem pode podem propoe proposta projeto parte
        parcialmente alguns algumas deve devem tenta tentou
        """
    ),
    articles=_set("a o as os esse essa esses essas este esta estes estas"),
)

_ENGLISH = Speech(
    common=_set(
        """
        about above across after again almost along already also always among another
        anyone anything are around ask asks away back because been before begin begins
        being below best better between big both bring brings call calls came can care
        change changes check choose come comes could decide decides depend depends does
        doing done down during each easy either else enough even ever every everyone
        everything explain explains far feel find finds first follow for from full gave
        get gets getting give gives giving goes going gone good got great had happen
        happens has have having help helps hence her here hers high him his hold holds
        how into its itself just keep keeps kept kind know known knows last late later
        learn least leave leaves let lets like likely little long look looks made make
        makes making many matter matters may maybe mean means meet might more most move
        much must need needs new next now off often old once one ones onto open other
        others our ours out over own part pay pays per perhaps pick place please
        problem problems prove
        put quite rather read real really remember right run runs said same say says see
        seem seems several shall she should show shows since small some someone
        something
        soon start started starts still such sure take takes talk talks tell tells than
        that the their them then there these they thing things think this those though
        through time times today together too toward tried try turn turns under
        understand until upon use used uses using very want wants was watch watches way
        ways well went were what when where whether which while who whole whom whose why
        will with within work works would write yes yet you your yours
        """
    ),
    turners=_set(
        """
        not no never none nobody nothing neither nor without cannot avoid avoids stop
        stops beware myth myths false fake lie lies less end ends ended lose loses lost
        against ban bans banned instead few hardly wrong mistake impossible hard
        """
    ),
    limits=_set(
        """
        if only unless except but however when whenever maybe perhaps almost nearly or
        until could might although while provided
        """
    ),
    quiet=_set(
        """
        death deaths dead died dies dying grief suicide cancer tumor illness disease
        diseases accident accidents tragedy victim victims abuse rape violence murder
        war
        wars funeral abortion
        """
    ),
    endings=_set(
        """
        repeals repealed abolishes abolished revokes revoked scraps scrapped annuls
        annulled
        """
    ),
    rules=_set(
        """
        art arts article articles section sections law laws rule rules act acts clause
        clauses decree decrees regulation regulations
        """
    ),
    doubts=_set(
        """
        that which who for will wants may proposes proposed proposal bill part partly
        some should would tries tried
        """
    ),
    articles=_set("a an the this that these those"),
)

SHORTENED = _set(
    "art arts dr dra sr sra inc ltda etc ex pag cap no mr mrs ms vs fig prof av"
)
"""Words that end with a point inside a sentence, in either language."""


def speech_of(language: str) -> Speech:
    """The words of ``language``."""
    return _ENGLISH if language == LANGUAGE_EN else _PORTUGUESE


__all__ = ["SHORTENED", "Speech", "speech_of"]
