import { reportFrameActivity } from "@/lib/user-activity";
import { EDIT_ATTRIBUTE } from "../constants";
import type { DrawingActions, DrawingContent, TextRange } from "../types";
import { drawInline, toTyped } from "./inline-text";
import { showColors, showStyle } from "./live-colors";
import { showPicture } from "./live-look";
import { isHandle, listenToMoves, onPage, showHandle } from "./move-handle";
import { looseAt, showMoves } from "./moves";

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

/** Each text as the API drew it, with the styles of its words. */
const drawn = new WeakMap<HTMLElement, string>();

/**
 * Whether the person is typing in the drawing. Its text keeps the focus there while
 * they use the panel beside it, and then the slide shows how the text looks.
 */
function isTyping(page: Document): boolean {
  const frame = page.defaultView?.frameElement;
  const outer = frame?.ownerDocument;
  if (!outer?.hasFocus()) {
    return true;
  }
  return [frame, outer.body, null].includes(outer.activeElement);
}

/** How many characters of `element` come before a place in it. */
function charactersTo(
  element: HTMLElement,
  node: Node,
  offset: number,
): number {
  const before = element.ownerDocument.createRange();
  before.selectNodeContents(element);
  before.setEnd(node, offset);
  return before.toString().length;
}

/** The place in `element` after so many characters, or its end. */
function placeAfter(element: HTMLElement, characters: number): [Node, number] {
  const texts = element.ownerDocument.createTreeWalker(
    element,
    NodeFilter.SHOW_TEXT,
  );
  let left = characters;
  let last: [Node, number] = [element, 0];
  while (texts.nextNode()) {
    const node = texts.currentNode as Text;
    if (left <= node.length) {
      return [node, left];
    }
    left -= node.length;
    last = [node, node.length];
  }
  return last;
}

/** Where the caret is in the text being typed, or both ends of a selection. */
interface Caret {
  path: string;
  anchor: number;
  focus: number;
}

function caretIn(page: Document): Caret | null {
  const element = textOf(page.activeElement);
  if (!element || !isTyping(page)) {
    return null;
  }
  const selection = page.getSelection();
  const at = (node: Node | null | undefined, offset = 0): number =>
    node && element.contains(node) ? charactersTo(element, node, offset) : 0;
  return {
    path: pathOf(element),
    anchor: at(selection?.anchorNode, selection?.anchorOffset),
    focus: at(selection?.focusNode, selection?.focusOffset),
  };
}

/** Draw the slide again; a text that is being typed stays as typed, caret included. */
export function redraw(
  page: Document,
  body: string,
  content: DrawingContent | undefined,
): void {
  const caret = caretIn(page);
  page.body.innerHTML = body;
  allTexts(page).forEach((each) => drawn.set(each, each.innerHTML));
  const element = caret && findText(page, caret.path);
  if (caret && element && content && !content.locked) {
    const typed = toTyped(content.texts[caret.path] ?? "");
    setEditable(element, content);
    if (element.textContent !== typed) {
      element.textContent = typed;
    }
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
  page
    .getSelection()
    ?.setBaseAndExtent(
      ...placeAfter(element, caret.anchor),
      ...placeAfter(element, caret.focus),
    );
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

/** Draw a text: as the API did while its words are the same, else with bold only. */
function drawText(element: HTMLElement, typed: string): void {
  const known = drawn.get(element);
  if (known !== undefined) {
    element.innerHTML = known;
    if (words(element.textContent) === words(typed)) {
      return;
    }
  }
  drawInline(element, typed);
}

/** Bring the drawing up to what was typed, on the slide or beside it. */
export function showContent(page: Document, content: DrawingContent): void {
  showPicture(page, content.look);
  showColors(page, content);
  for (const element of allTexts(page)) {
    const path = pathOf(element);
    setEditable(element, content);
    showStyle(element, path, content);
    element.toggleAttribute("data-selected", path === content.selected);
    const typed = toTyped(content.texts[path] ?? "");
    const focused = page.activeElement === element && isTyping(page);
    if (focused && element.textContent !== typed) {
      const caret = caretIn(page) ?? { path, anchor: 0, focus: 0 };
      element.textContent = typed;
      putCaret(page, caret);
    } else if (!focused && isBehind(element, typed)) {
      drawText(element, typed);
    }
    element.dataset.shown = typed;
  }
  showMoves(page, content.look);
  showHandle(page, content);
}

/** The characters selected in `element`; null for a caret or a wider selection. */
function selectedIn(page: Document, element: HTMLElement): TextRange | null {
  const selection = page.getSelection();
  if (!selection || selection.isCollapsed || selection.rangeCount === 0) {
    return null;
  }
  const range = selection.getRangeAt(0);
  if (!element.contains(range.commonAncestorContainer)) {
    return null;
  }
  const start = charactersTo(element, range.startContainer, range.startOffset);
  return { start, end: start + range.toString().length };
}

/** Show the bold marks of a text that is about to be typed on. */
function showTyped(element: HTMLElement): void {
  const typed = element.dataset.shown;
  if (typed !== undefined && element.textContent !== typed) {
    element.textContent = typed;
  }
}

/** Enter adds no line and keeps the caret, so what is typed next is not lost.
 * A key that an input method is using is left to it. */
function onKey(
  event: KeyboardEvent,
  actions: DrawingActions | undefined,
): void {
  if (event.isComposing) {
    return;
  }
  if (event.key === "Enter") {
    event.preventDefault();
    return;
  }
  if (event.key === "Escape") {
    event.preventDefault();
    textOf(event.target)?.blur();
    return;
  }
  if (actions) {
    undoOnKey(event, actions);
  }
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
 * While a text is typed it shows its bold marks, and afterwards bold again. What was
 * selected in it counts until then, so words stay chosen when a button is pressed.
 */
export function listen(
  page: Document,
  actions: () => (DrawingActions & DrawingContent) | undefined,
): () => void {
  let typedIn: HTMLElement | null = null;
  const stop = onPage(page, {
    focusin: (event) => {
      const element = textOf(event.target);
      typedIn = element;
      if (element) {
        showTyped(element);
        actions()?.select(pathOf(element));
      }
    },
    selectionchange: () => {
      if (typedIn?.isConnected) {
        actions()?.choose(pathOf(typedIn), selectedIn(page, typedIn));
      }
    },
    focusout: ({ target }) => {
      const element = textOf(target);
      typedIn = null;
      if (element) {
        drawText(element, element.textContent);
      }
    },
    input: (event) => {
      const element = textOf(event.target);
      if (element) {
        actions()?.type(pathOf(element), element.textContent);
      }
    },
    click: ({ target }) => {
      reportFrameActivity();
      if (!isHandle(target)) {
        const element = textOf(target);
        actions()?.select(element ? pathOf(element) : looseAt(target));
      }
    },
    keydown: (event) => {
      reportFrameActivity();
      onKey(event, actions());
    },
  });
  const stopMoves = listenToMoves(page, actions);
  return () => {
    stop();
    stopMoves();
  };
}
