import { LANGUAGE_EN } from "../constants";

const BOLD = /\*\*([\s\S]+?)\*\*/g;
const OPEN_TAG = /<strong>/gi;
const CLOSE_TAG = /<\/strong>/gi;
const STRONG = "strong";

/** The stored text as a person types it: bold is written with two asterisks. */
export function toTyped(text: string): string {
  return text.replace(OPEN_TAG, "**").replace(CLOSE_TAG, "**");
}

/** What was typed, as each language stores it: English keeps bold in tags. */
export function toStored(typed: string, language: string): string {
  return language === LANGUAGE_EN
    ? typed.replace(BOLD, `<${STRONG}>$1</${STRONG}>`)
    : typed;
}

/** Fill `element` with `text`, its bold parts drawn bold. */
export function drawInline(element: HTMLElement, text: string): void {
  const { ownerDocument } = element;
  const parts = toTyped(text).split(BOLD);
  element.replaceChildren(
    ...parts.map((part, position) => {
      if (position % 2 === 0) {
        return ownerDocument.createTextNode(part);
      }
      const strong = ownerDocument.createElement(STRONG);
      strong.textContent = part;
      return strong;
    }),
  );
}
