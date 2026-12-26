import { EDIT_ATTRIBUTE } from "../constants";
import type { DrawingActions, DrawingContent } from "../types";
import { drawInline, toTyped } from "./inline-text";

const TEXTS = `[${EDIT_ATTRIBUTE}]`;
const EDITABLE = "plaintext-only";
const TEXTBOX = "textbox";

function allTexts(page: Document): HTMLElement[] {
  return [...page.querySelectorAll<HTMLElement>(TEXTS)];
}

function pathOf(element: Element): string {
  return element.getAttribute(EDIT_ATTRIBUTE) ?? "";
}

function textOf(target: EventTarget | null): HTMLElement | null {
  return (target as Element | null)?.closest<HTMLElement>(TEXTS) ?? null;
}

/** Where the caret is in the text being typed. */
interface Caret {
  path: string;
  offset: number;
}

function caretIn(page: Document): Caret | null {
  const element = textOf(page.activeElement);
  if (!element) {
    return null;
  }
  const offset = page.getSelection()?.focusOffset ?? 0;
  return { path: pathOf(element), offset };
}

/** Draw the slide again; a text that is being typed stays as typed, caret included. */
export function redraw(
  page: Document,
  body: string,
  content: DrawingContent | undefined,
): void {
  const caret = caretIn(page);
  page.body.innerHTML = body;
  const element = caret && findText(page, caret.path);
  if (caret && element && content && !content.locked) {
    const typed = toTyped(content.texts[caret.path] ?? "");
    setEditable(element, content);
    element.textContent = typed;
    element.dataset.shown = typed;
    putCaret(page, caret);
  }
}

/** Type on in the same text after the drawing was replaced. */
function putCaret(page: Document, caret: Caret): void {
  const element = findText(page, caret.path);
  if (!element) {
    return;
  }
  element.focus();
  const text = element.firstChild;
  if (text) {
    const length = text.textContent?.length ?? 0;
    page.getSelection()?.collapse(text, Math.min(caret.offset, length));
  }
}

export function findText(page: Document, path: string): HTMLElement | null {
  return allTexts(page).find((each) => pathOf(each) === path) ?? null;
}

function setEditable(element: HTMLElement, content: DrawingContent): void {
  if (content.locked) {
    element.removeAttribute("contenteditable");
    element.removeAttribute("tabindex");
    element.removeAttribute("role");
    return;
  }
  element.setAttribute("contenteditable", EDITABLE);
  element.setAttribute("tabindex", "0");
  element.setAttribute("role", TEXTBOX);
  element.setAttribute("aria-label", content.names(pathOf(element)));
}

/** The words alone: the drawing breaks lines and leaves out the marks. */
function words(text: string): string {
  return text.replaceAll(/[\s*`]/g, "").toLowerCase();
}

/** Whether the drawing still shows another text than the one typed. */
function isBehind(element: HTMLElement, typed: string): boolean {
  const { shown } = element.dataset;
  return shown === undefined
    ? words(element.textContent) !== words(typed)
    : shown !== typed;
}

/** Bring the drawing up to what was typed, on the slide or beside it. */
export function showContent(page: Document, content: DrawingContent): void {
  for (const element of allTexts(page)) {
    const path = pathOf(element);
    setEditable(element, content);
    element.toggleAttribute("data-selected", path === content.selected);
    const typed = toTyped(content.texts[path] ?? "");
    const focused = page.activeElement === element;
    if (focused && element.textContent !== typed) {
      const caret = caretIn(page) ?? { path, offset: 0 };
      element.textContent = typed;
      putCaret(page, caret);
    } else if (!focused && isBehind(element, typed)) {
      drawInline(element, typed);
    }
    element.dataset.shown = typed;
  }
}

function onKey(event: KeyboardEvent, actions: DrawingActions): void {
  if (event.key === "Enter" || event.key === "Escape") {
    event.preventDefault();
    textOf(event.target)?.blur();
    return;
  }
  undoOnKey(event, actions);
}

/** Ctrl+Z, Ctrl+Shift+Z and Ctrl+Y, with Command on a Mac. */
export function undoOnKey(
  event: KeyboardEvent,
  { undo, redo }: Pick<DrawingActions, "undo" | "redo">,
): void {
  if (!(event.ctrlKey || event.metaKey)) {
    return;
  }
  const key = event.key.toLowerCase();
  const again = key === "y" || (key === "z" && event.shiftKey);
  if (!again && key !== "z") {
    return;
  }
  event.preventDefault();
  (again ? redo : undo)();
}

/**
 * Listen to what a person does in the drawing; the drawing itself runs no script.
 * While a text is typed it shows its bold marks, and afterwards bold again.
 */
export function listen(
  page: Document,
  actions: () => DrawingActions | undefined,
): () => void {
  const stops: (() => void)[] = [];
  const on = <Name extends keyof DocumentEventMap>(
    name: Name,
    handle: (event: DocumentEventMap[Name]) => void,
  ): void => {
    page.addEventListener(name, handle);
    stops.push(() => page.removeEventListener(name, handle));
  };

  on("focusin", (event) => {
    const element = textOf(event.target);
    const typed = element?.dataset.shown;
    if (element && typed !== undefined && element.textContent !== typed) {
      element.textContent = typed;
    }
    if (element) {
      actions()?.select(pathOf(element));
    }
  });
  on("focusout", (event) => {
    const element = textOf(event.target);
    if (element) {
      drawInline(element, element.textContent);
    }
  });
  on("input", (event) => {
    const element = textOf(event.target);
    if (element) {
      actions()?.type(pathOf(element), element.textContent);
    }
  });
  on("click", (event) => {
    const element = textOf(event.target);
    actions()?.select(element ? pathOf(element) : null);
  });
  on("keydown", (event) => {
    const current = actions();
    if (current) {
      onKey(event, current);
    }
  });
  return () => stops.forEach((stop) => stop());
}
