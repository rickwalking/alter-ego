"""The words that decide what a slide's drawing shows, in both languages.

A star stands for any ending. Texts are compared without accents and in small letters.
A place without a word of its own is never guessed.
"""

from __future__ import annotations

from enum import StrEnum

from .pieces import Building, Sill, Street


class World(StrEnum):
    """What a carousel or a slide is about, as far as the town can show it."""

    HOME = "home"
    HEALTH = "health"
    LAW = "law"
    FOOD = "food"
    TECH = "tech"
    LEARNING = "learning"
    MONEY = "money"
    INDUSTRY = "industry"
    TRAVEL = "travel"
    COUNTRY = "country"
    SELLING = "selling"
    PRESS = "press"
    CARS = "cars"


WORLD_WORDS: dict[World, str] = {
    World.HOME: (
        "casa|casas|moradi*|residenc*|imovel|imoveis|apartament*|aluguel|vizinh*|"
        "quintal|"
        "telhad*|familia|condomini*|lar|home|house|housing|apartment|rent|neighbo*|"
        "roof|"
        "family|seguro resid*|apolice|segurad*|beneficiari*"
    ),
    World.HEALTH: (
        "saude|clinica|medic*|consulta|hospital*|paciente|exame|vacina|doenc*|sintoma*|"
        "tratament*|terapia*|dentista|dente|enferm*|remedio|sono|dor|dores|"
        "pressao alta|"
        "coracao|fisioterap*|nutric*|pele|cirurgi*|diagnostic*|health|doctor|patient*|"
        "clinic*|disease|symptom*|vaccin*|sleep|pain|heart|skin|surgery|dental"
    ),
    World.LAW: (
        "lei|leis|direito|advogad*|juridic*|juiz|juiza|tribunal|justica|"
        "processo judicial|"
        "acao judicial|contrato|clausula|heranca|inventario|testament*|divorcio|"
        "trabalhista*|lgpd|multa|rescis*|testemunha|law|laws|lawyer|legal|court|judge|"
        "contract|lawsuit|inheritance|divorce|clause|attorney"
    ),
    World.FOOD: (
        "comida|receita|bolo|pao|paes|padaria|cozinh*|restaurante|cafe|massa|forno|"
        "fermento|farinha|tempero|acucar|chocolate|queijo|jantar|almoco|ingrediente*|"
        "food|recipe|cake|bread|bakery|kitchen|restaurant|coffee|oven|flour|sugar|"
        "cheese|dinner|lunch|ingredient*|batter"
    ),
    World.TECH: (
        "inteligencia artificial|modelo de linguagem|modelo aberto|algoritm*|software|"
        "aplicativ*|programa de computador|codigo|agente|agentes|chatbot|dados|nuvem|"
        "servidor|computador|token|tokens|benchmark|api|startup|robo|robos|chip|chips|"
        "openai|anthropic|claude|gpt|gemini|llama|nvidia|artificial intelligence|"
        "language model|open model|"
        "algorithm*|app|apps|code|coding|agent|agents|cloud|server|computer|robot"
    ),
    World.LEARNING: (
        "escola|aluno|aluna|professor|estud*|curso|aula|aulas|prova|vestibular|"
        "faculdade|"
        "universidade|aprend*|ensin*|livro|leitura|pesquisa cientific|ciencia|school|"
        "student|teacher|course|lesson|class|exam|college|universit*|learn*|book|"
        "science"
    ),
    World.MONEY: (
        "dinheiro|banco|bancos|juros|investi*|poupanca|salario|imposto|inflacao|"
        "orcamento|financ*|credito|divida|cartao|renda|bolsa de valores|aposentadoria|"
        "money|bank|interest rate|invest|savings|salary|tax|taxes|inflation|budget|"
        "credit|debt|loan|retirement"
    ),
    World.INDUSTRY: (
        "fabrica|industri*|maquina|producao|operario|engenharia|energia|eletric*|obra|"
        "obras|construc*|estoque|logistic*|armazem|factory|industr*|machine|"
        "manufactur*|"
        "engineer*|energy|electric|construction|warehouse|logistics"
    ),
    World.TRAVEL: (
        "viag|viaj*|turis*|hotel|passagem|aeroporto|trem|metro|onibus|mala|roteiro|"
        "transporte|travel|trip|tourist*|airport|train|subway|bus|luggage|journey"
    ),
    World.COUNTRY: (
        "fazenda|sitio|rural|agricult*|agro|colheita|plantio|plantar|horta|animal|"
        "animais|gado|floresta|natureza|ambiental|sustentab*|farm|harvest|crop|garden|"
        "livestock|forest|nature|environment|sustainab*"
    ),
    World.SELLING: (
        "loja|lojas|venda|vendas|vender|cliente|clientes|comerci*|varejo|mercado|"
        "produto|preco|marca|marketing|empreend*|negocio|compra|compras|store|shop|"
        "sales|sell|selling|customer|retail|product|price|brand|entrepreneur*|business"
    ),
    World.PRESS: (
        "noticia|jornal|imprensa|reportagem|revista|midia|post|posts|instagram|"
        "internet|celular|telefone|news|newspaper|press|magazine|media|phone"
    ),
    World.CARS: (
        "carro|carros|veiculo|motorista|transito|oficina|mecanic*|pneu|motor|moto|"
        "car|cars|vehicle|driver|traffic|mechanic*|tire|motorcycle"
    ),
}

WORLD_BUILDINGS: dict[World, tuple[Building, ...]] = {
    World.HOME: (
        Building.TWO_STOREY,
        Building.VERANDA,
        Building.GARAGE,
        Building.NARROW,
        Building.STILTS,
        Building.COTTAGE,
    ),
    World.HEALTH: (Building.CLINIC, Building.VERANDA, Building.NARROW, Building.OFFICE),
    World.LAW: (Building.COURT, Building.OFFICE, Building.TWO_STOREY, Building.KIOSK),
    World.FOOD: (Building.BAKERY, Building.VERANDA, Building.SHOP, Building.BARN),
    World.TECH: (
        Building.OBSERVATORY,
        Building.ANTENNA,
        Building.OFFICE,
        Building.WORKSHOP,
        Building.SCHOOL,
    ),
    World.LEARNING: (
        Building.SCHOOL,
        Building.OBSERVATORY,
        Building.KIOSK,
        Building.NARROW,
    ),
    World.MONEY: (Building.OFFICE, Building.SHOP, Building.TWO_STOREY, Building.KIOSK),
    World.INDUSTRY: (
        Building.FACTORY,
        Building.WORKSHOP,
        Building.STATION,
        Building.OFFICE,
    ),
    World.TRAVEL: (
        Building.STATION,
        Building.VERANDA,
        Building.KIOSK,
        Building.COTTAGE,
    ),
    World.COUNTRY: (Building.BARN, Building.COTTAGE, Building.VERANDA, Building.STILTS),
    World.SELLING: (Building.SHOP, Building.KIOSK, Building.BAKERY, Building.OFFICE),
    World.PRESS: (
        Building.KIOSK,
        Building.ANTENNA,
        Building.TWO_STOREY,
        Building.OFFICE,
    ),
    World.CARS: (
        Building.WORKSHOP,
        Building.GARAGE,
        Building.STATION,
        Building.FACTORY,
    ),
}

STREET_WORDS: dict[Street, str] = {
    Street.CAR: "carro|carros|veiculo|motorista|transito|car|cars|vehicle|driver",
    Street.BICYCLE: "bicicleta|ciclis*|pedal|exercici*|bicycle|bike|cycling|exercise",
    Street.DOG: "cachorr*|cao|caes|pet|pets|veterinari*|dog|dogs|puppy",
    Street.CAT: "gato|gatos|gata|cat|cats|kitten",
    Street.LAUNDRY: "roupa|roupas|varal|vendaval|clothes|laundry|windstorm",
    Street.BOAT: "barco|pesca|rio|rios|boat|fishing|river",
    Street.TANK: "encanament*|saneament*|plumbing",
    Street.PALM: "praia|ferias|verao|litoral|beach|holiday|vacation|summer",
    Street.TREE: "arvore|floresta|natureza|parque|tree|forest|nature|park",
    Street.POTS: "planta|plantas|jardim|horta|plant|plants|garden",
    Street.LAMP: "luz|energia|eletric*|noite|light|energy|electric|night",
    Street.BENCH: "espera|esperar|descans*|conversa|wait|waiting|rest|conversation",
}
STREET_TURNS = (
    Street.TREE,
    Street.BICYCLE,
    Street.LAMP,
    Street.POTS,
    Street.PINE,
    Street.DOG,
    Street.BENCH,
    Street.CAT,
)
"""What stands in the street where the text names nothing of it."""

SILL_WORDS: dict[Sill, str] = {
    Sill.SCREEN: WORLD_WORDS[World.TECH],
    Sill.JARS: "remedio|medicament*|vitamina|dose|vacina|medicine|vitamin|drug|vaccine",
    Sill.PAN: "cozinh*|forno|receita|panela|comida|cook|oven|recipe|food|batter",
    Sill.CUP: "cafe|cha|bebida|agua|pausa|coffee|tea|drink|water|break",
    Sill.COINS: "dinheiro|preco|custa|custo|juros|salario|economi*|money|price|"
    "cost|costs|salary|saving*|fee",
    Sill.CLOCK: "hora|horas|prazo|minuto|minutos|hour|hours|deadline|minute|minutes",
    Sill.LETTER: "contrato|proposta|document*|apolice|assin*|formulario|clausula|carta|"
    "contract|proposal|policy|sign|form|clause|letter|receipt",
    Sill.BOOKS: "livro|estud*|leia|leitura|lei|leis|aprend*|pesquis*|book|study|read|"
    "law|"
    "learn*|research",
    Sill.LAMP: "luz|ideia|noite|sono|light|idea|night|sleep",
    Sill.PERSON: "pergunt|converse|conversa|fale|pessoa|cliente|medic*|advogad*|ask|"
    "talk|"
    "person|people|customer|doctor|lawyer",
    Sill.CAT: "gato|pet|pets|cat",
    Sill.PLANT: "planta|plantas|jardim|horta|natureza|plant|plants|garden|nature",
}
SILL_TURNS = (Sill.PERSON, Sill.PLANT, Sill.CAT, Sill.LAMP, Sill.CUP, Sill.BOOKS)
"""What is on the sill where a point names nothing to show."""

RAIN_WORDS = (
    "chuva|chuvas|chuvos*|chovend|temporal|temporais|tempestade|alagament*|alaga|"
    "alagar|"
    "enchente|inundac*|granizo|goteira|rain|rains|rainy|storm|storms|flood|floods|"
    "flooding|hail"
)
FLOOD_WORDS = "alagament*|alaga|alagar|enchente|inundac*|flood|floods|flooding"
BOLT_WORDS = "queda de raio|raios|relampago|trovao|trovoada|lightning|thunder"
WIND_WORDS = (
    "vendaval|ventania|vento forte|ventos fortes|ciclone|windstorm|gale|cyclone"
)
FIGURATIVE = (
    r"\b(?:chuva|enxurrada|tempestade|enchente|onda|rain|flood|storm|hail)s? "
    r"(?:de|of) (?!granizo|raio|verao|vento|areia|hail)\w+|"
    r"\b(?:tempestade cerebral|raios x|raios solares|raios uv)\b"
)
"""Weather that is only a way of speaking: a storm of ideas, a flood of messages."""

__all__ = [
    "BOLT_WORDS",
    "FIGURATIVE",
    "FLOOD_WORDS",
    "RAIN_WORDS",
    "SILL_TURNS",
    "SILL_WORDS",
    "STREET_TURNS",
    "STREET_WORDS",
    "WIND_WORDS",
    "WORLD_BUILDINGS",
    "WORLD_WORDS",
    "World",
]
