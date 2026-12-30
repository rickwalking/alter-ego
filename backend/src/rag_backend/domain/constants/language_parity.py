"""What a text says in Portuguese and in English, compared by its figures and size.

A figure can be a digit in one language and a word in the other ("50%" and "half",
"25/11" and "November 25"), so the words below count as the figure they stand for.
Articles that are also a number ("um", "one") are left out: they say nothing.
A translation under ``MIN_SIZE_SHARE`` of the other text dropped part of it; short texts
are not judged by size.
"""

from __future__ import annotations

MIN_SIZE_SHARE = 0.45
MIN_SIZE_CHARS = 80

GAP_MISSING_PT = "The Portuguese text is missing; the English one says: {text}"
GAP_MISSING_EN = "The English text is missing; translate the Portuguese source"
GAP_SAME = (
    "The English text is the Portuguese one. Translate it; a name or a term that "
    "English uses too stays as it is"
)
GAP_READS_ENGLISH = (
    "The Portuguese text is written in English. Write it in Brazilian Portuguese; "
    "names and terms Portuguese uses too stay as they are. "
    "The English version says: {text}"
)
GAP_READS_PORTUGUESE = (
    "The English text is written in Portuguese. Translate the Portuguese source"
)
GAP_FIGURES = (
    "The two languages give different figures (only in Portuguese: {pt}; only in "
    "English: {en}). Translate the Portuguese source again, with its figures"
)
GAP_QUESTION = (
    "Only one language asks a question here. Translate the Portuguese source again"
)
GAP_SIZE = (
    "One language says much more than the other. Translate the whole Portuguese "
    "source again, adding nothing"
)
GAP_PHRASE_LEFT = (
    "Portuguese words of the author were left in the English text: {phrases}. Say them "
    "the way an English speaker would talk to the reader, even when the author's voice "
    "lists them; change nothing else"
)
GAP_NONE = "none"
GAP_QUOTE_CHARS = 300

NAME_PARTICLES: frozenset[str] = frozenset({
    "a", "and", "da", "das", "de", "di", "do", "dos", "e", "la", "of", "the", "van",
    "von",
})  # fmt: skip

SCALE_WORDS: dict[str, int] = {
    "mil": 10**3, "thousand": 10**3,
    "milhão": 10**6, "milhões": 10**6, "mi": 10**6, "million": 10**6, "millions": 10**6,
    "mm": 10**6, "bilhão": 10**9, "bilhões": 10**9, "bi": 10**9, "billion": 10**9,
    "billions": 10**9, "bn": 10**9,
    "trilhão": 10**12, "trilhões": 10**12, "tri": 10**12, "trillion": 10**12,
    "trillions": 10**12, "tn": 10**12,
}  # fmt: skip
SCALE_LETTERS: dict[str, int] = {
    "k": 10**3, "K": 10**3, "M": 10**6, "B": 10**9, "T": 10**12,
}  # fmt: skip
"""Read only when they touch the figure: "8k", "1.5M"; "5 M" may be metres."""

HALF_WORDS = frozenset({"half", "meio"})

FIGURE_WORDS: dict[str, tuple[str, ...]] = {
    "0": ("zero",),
    "1": ("um", "uma", "one", "primeiro", "primeira", "first", "janeiro", "january",
          "jan", "once", "single", "único", "única"),
    "2": ("dois", "duas", "two", "segundo", "segunda", "second", "twice", "fevereiro",
          "february", "feb", "fev", "ambos", "ambas", "both", "dobro", "double"),
    "3": ("três", "three", "terceiro", "terceira", "third", "março", "march", "mar",
          "triplo", "triple"),
    "4": ("quatro", "four", "quarto", "quarta", "fourth", "abril", "april", "apr",
          "abr"),
    "5": ("cinco", "five", "quinto", "quinta", "fifth", "maio", "may", "mai"),
    "6": ("seis", "six", "sexto", "sexta", "sixth", "junho", "june", "jun"),
    "7": ("sete", "seven", "sétimo", "sétima", "seventh", "julho", "july", "jul"),
    "8": ("oito", "eight", "oitavo", "oitava", "eighth", "agosto", "august", "aug",
          "ago"),
    "9": ("nove", "nine", "nono", "nona", "ninth", "setembro", "september", "sep",
          "sept", "set"),
    "10": ("dez", "ten", "décimo", "décima", "tenth", "outubro", "october", "oct",
           "out"),
    "11": ("onze", "eleven", "novembro", "november", "nov"),
    "12": ("doze", "twelve", "dezembro", "december", "dec", "dúzia", "dozen"),
    "13": ("treze", "thirteen"),
    "14": ("quatorze", "catorze", "fourteen"),
    "15": ("quinze", "fifteen"),
    "16": ("dezesseis", "sixteen"),
    "17": ("dezessete", "seventeen"),
    "18": ("dezoito", "eighteen"),
    "19": ("dezenove", "nineteen"),
    "20": ("vinte", "twenty"),
    "24": ("day", "dia", "diário", "daily"),
    "25": ("quarter", "quarto"),
    "30": ("trinta", "thirty"),
    "40": ("quarenta", "forty"),
    "50": ("cinquenta", "fifty", "metade", "meio", "meia", "half"),
    "60": ("sessenta", "sixty"),
    "70": ("setenta", "seventy"),
    "80": ("oitenta", "eighty"),
    "90": ("noventa", "ninety"),
    "100": ("cem", "cento", "hundred", "todo", "toda", "todos", "todas", "all"),
    "1000": ("mil", "thousand"),
}  # fmt: skip

__all__ = [
    "FIGURE_WORDS",
    "GAP_FIGURES",
    "GAP_MISSING_EN",
    "GAP_MISSING_PT",
    "GAP_NONE",
    "GAP_PHRASE_LEFT",
    "GAP_QUESTION",
    "GAP_QUOTE_CHARS",
    "GAP_READS_ENGLISH",
    "GAP_READS_PORTUGUESE",
    "GAP_SAME",
    "GAP_SIZE",
    "HALF_WORDS",
    "MIN_SIZE_CHARS",
    "MIN_SIZE_SHARE",
    "NAME_PARTICLES",
    "SCALE_LETTERS",
    "SCALE_WORDS",
]
