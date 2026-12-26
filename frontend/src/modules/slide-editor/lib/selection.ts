import type { TextRange } from "../types";

const TAG = /<\/?strong>/gi;
const TYPED_TAG_LENGTH = 2;
const WORD = /[\p{L}\p{N}]/u;

/** The words at a place of a stored text, counted as the API counts them. */
export interface StoredWords {
  start: number;
  end: number;
  words: string;
}

/** What is selected in a field; null for a caret. */
export function rangeOf(field: HTMLTextAreaElement): TextRange | null {
  const { selectionStart: start, selectionEnd: end } = field;
  return start === end ? null : { start, end };
}

function insideWord(text: string, at: number): boolean {
  return WORD.test(text[at - 1] ?? "") && WORD.test(text[at] ?? "");
}

/** The range with the words it cuts taken whole; null when it holds no word. */
export function wholeWords(text: string, range: TextRange): TextRange | null {
  let { start, end } = range;
  if (!WORD.test(text.slice(start, end))) {
    return null;
  }
  while (insideWord(text, start)) {
    start -= 1;
  }
  while (insideWord(text, end)) {
    end += 1;
  }
  return { start, end };
}

/** Where a place of the typed text is in the stored one, whose bold may be in tags. */
function storedPlace(stored: string, typed: number): number {
  let longer = 0;
  for (const tag of stored.matchAll(TAG)) {
    if (tag.index - longer + TYPED_TAG_LENGTH > typed) {
      return Math.min(typed + longer, tag.index);
    }
    longer += tag[0].length - TYPED_TAG_LENGTH;
  }
  return typed + longer;
}

const characters = (text: string): number => Array.from(text).length;

/** The range of a typed text in the stored one; without a range, all of it. */
export function storedWords(
  stored: string,
  range: TextRange | null,
): StoredWords {
  const from = range ? storedPlace(stored, range.start) : 0;
  const to = range ? storedPlace(stored, range.end) : stored.length;
  const words = stored.slice(from, to);
  const start = characters(stored.slice(0, from));
  return { start, end: start + characters(words), words };
}
