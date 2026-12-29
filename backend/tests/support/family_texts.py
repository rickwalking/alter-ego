"""The texts of the carousels the design families are tried with."""

from __future__ import annotations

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

REAL: dict[str, Texts] = {
    "pt": SHORT["pt"]
    | {
        "cover": (
            "Todo mundo olha o forno. O bolo sola antes.",
            "Gente, mexer demais deixa a massa pesada. Vá com calma com o óleo. O "
            "bolo pode solar pelo preparo, então olhe a colher antes de culpar o "
            "forno, minha querida.",
        ),
        "table": ("O problema costuma começar na massa",),
        "table_titles": (
            "Mexer demais pode",
            "A forma de misturar",
            "O preparo anterior ao",
            "Massa pesada e compacta",
        ),
        "table_bodies": (
            "Ser um dos vilões.",
            "O óleo também merece atenção.",
            "Forno influencia o resultado.",
            "São sinais do problema.",
        ),
        "table_said": (
            "Na minha cozinha, bolo pesadinho quase sempre começa antes de ir ao "
            "forno, minha querida. Mexer demais é um perigo, gente. Quando a "
            "massa já está misturada, eu paro a colher. Insistir não deixa o bolo "
            "melhor, só deixa ele mais compacto. Com o óleo também tenho cuidado. "
            "Eu incorporo devagar, mexendo com calma, até não ver mais aquela "
            "parte separada brilhando. Essa parte é chata de explicar, mas "
            "simples de fazer: menos pressa e menos colher na massa. O forno já "
            "vem depois. O cuidado bom é agora, na tigela. Faça com calma e me "
            "conte como ficou o seu.",
        ),
        "text1": (
            "Mexer menos muda o cuidado com a massa",
            "Gente, saiba parar de mexer. Quando a massa ficar homogênea, sem "
            "bolinha de farinha, já basta. Mexer demais leva a um bolo pesado, "
            "minha querida.",
        ),
        "text2": (
            "O óleo não é um detalhe da receita",
            "Gente, o óleo não é detalhe de bolo, não. Antes de trocar tudo de "
            "ingrediente, olhe como ele foi entrando na massa. É ali que eu "
            "revisaria primeiro, com calma.",
        ),
        "text3": (
            "O forno não apaga os erros do preparo",
            "Gente, o forno não arruma tudo. Cuide da massa antes de assar, com "
            "calma ao mexer e juntar o óleo. O bolo leva ao forno o que foi feito "
            "na tigela. Vá devagarinho, minha querida.",
        ),
        "steps": ("Revise a massa antes de culpar o forno",),
        "steps_titles": (
            "Evite",
            "Dê atenção à",
            "Use a massa pesada ou compacta",
            "Anote",
        ),
        "steps_bodies": (
            "Mexer demais.",
            "Mistura do óleo.",
            "Como pista para rever o preparo.",
            "O que mudou na massa.",
        ),
        "steps_said": (
            "Gente, antes de brigar com o forno, dá uma olhada na massa, viu? Na "
            "minha cozinha, quando o bolo sai pesado e solado, quase sempre o "
            "primeiro lugar que eu reviso é a mexida. Eu mexo só até juntar tudo, "
            "minha querida. Passou disso, eu paro a colher. E o óleo também "
            "merece carinho. Eu coloco devagarinho, misturando com calma, sem "
            "fazer escândalo na tigela. Se o bolo sair compacto de novo, não fica "
            "triste não. Volta na massa, faz devagar e tenta outra vez. Na minha "
            "cozinha é assim que a gente aprende.",
        ),
    },
    "en": SHORT["en"]
    | {
        "cover": (
            "Everyone watches the oven. The cake sinks first.",
            "We watch the oven and forget the batter. Overmixing weighs it down, "
            "and oil needs careful mixing. Don't blame the oven before checking "
            "your spoon.",
        ),
        "table": ("The problem often starts with the batter",),
        "table_titles": (
            "Overmixing can",
            "The way of mixing",
            "Preparation before baking",
            "Heavy, dense batter",
        ),
        "table_bodies": (
            "Being one of the culprits.",
            "The oil also deserves attention.",
            "The oven influences the result.",
            "They are signs of the problem.",
        ),
        "table_said": (
            "In my kitchen, a heavy cake almost always starts going wrong before "
            "it goes in the oven, my dear. Overmixing is dangerous, folks. Once "
            "the batter is combined, I stop with the spoon. Stirring more doesn't "
            "make the cake better, just denser. I'm careful with the oil too. I "
            "add it slowly, mixing gently, until there's no shiny separated patch "
            "left. This is hard to explain but easy to do: less rushing and less "
            "stirring. The oven comes later. The care that matters is now, in the "
            "bowl. Take your time and tell me how yours turns out.",
        ),
        "text1": (
            "Mixing less changes how you care for the batter",
            "Caring for the batter also means knowing when to stop mixing. Stop "
            "as soon as it is smooth, with no flour lumps. Unneeded overmixing "
            "can lead to a heavy, compact cake. That is more love for the batter.",
        ),
        "text2": (
            "Oil is not a recipe detail",
            "Oil is no small detail in a cake. Before swapping out ingredients, "
            "look at how it went into the batter. That is where I would review "
            "first, calmly and carefully.",
        ),
        "text3": (
            "The oven does not erase preparation mistakes",
            "The oven will not fix it all. Care for the batter before baking. How "
            "you mix and add the oil makes a difference. The cake takes into the "
            "oven what happened in the bowl. Go slowly and check with care.",
        ),
        "steps": ("Check the batter before blaming the oven",),
        "steps_titles": (
            "Avoid",
            "Pay attention to the dough",
            "Use heavy or dense batter",
            "Write it down",
        ),
        "steps_bodies": (
            "Overmixing.",
            "Mixing the oil.",
            "As a clue to review the preparation.",
            "What changed in the batter.",
        ),
        "steps_said": (
            "Folks, before picking a fight with the oven, take a look at the "
            "batter, okay? In my kitchen, when a cake comes out heavy and dense, "
            "the first thing I check is almost always the mixing. I stir just "
            "until everything comes together, my dear. Past that point, I put the "
            "spoon down. And the oil deserves some care too. I add it slowly, "
            "mixing gently, without making a fuss in the bowl. If the cake turns "
            "out compact again, don't feel sad. Go back to the batter, take it "
            "slow and try again. That's how we learn in my kitchen.",
        ),
    },
}
"""A carousel as the pipeline wrote it, with a text over the lists of 500 letters."""

__all__ = ["LONGEST", "REAL", "SHORT", "Texts"]
