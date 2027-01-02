/** Gherkin: tests/features/slide-editor-ae0710.feature */
import { afterEach, describe, expect, it, vi } from "vitest";
import { NO_LOOK } from "@/schemas/slide-look";
import { listenForActivity } from "@/lib/user-activity";
import type { SlideWork } from "@/schemas/slide-editor";
import { SlideEditorApi } from "@/test/slide-editor-api";
import { MAX_UNDO_STEPS, TYPING_PAUSE_MS } from "../constants";
import { pageFonts, takeApart, withSmallPictures } from "./drawing";
import { changed, newHistory, redone, undone } from "./history";
import { excerptOf } from "./issues";
import { listen, showContent } from "./live-texts";
import {
  adopted,
  nextSave,
  onTopOf,
  putBack,
  withArranged,
  withText,
} from "./slides";
import { textName } from "./text-names";

const TITLE = { slide: 1, language: "pt", path: "heading" };

const deck = (): SlideWork[] => new SlideEditorApi().slides;
const approved = (slides: SlideWork[]): SlideWork[] =>
  slides.map((one) => ({ ...one, approved: true }));

describe("history", () => {
  // Scenario: Undo and redo
  it("takes a word typed without a pause as one step", () => {
    const type = (from: ReturnType<typeof newHistory>, at: number) =>
      changed(from, {
        slides: withText(from.slides, TITLE, String(at)),
        slide: 1,
        typing: { key: "title", at },
      });
    const once = type(type(newHistory(deck()), 0), 100);
    expect(once.past).toHaveLength(1);
    expect(type(once, 100 + TYPING_PAUSE_MS).past).toHaveLength(2);
    expect(undone(newHistory(deck())).future).toEqual([]);
    expect(redone(once)).toBe(once);
  });

  it("keeps only so many steps", () => {
    let history = newHistory(deck());
    for (let step = 0; step <= MAX_UNDO_STEPS; step += 1) {
      history = changed(history, { slides: deck(), slide: 1 });
    }
    expect(history.past).toHaveLength(MAX_UNDO_STEPS);
  });
});

describe("saving", () => {
  // Scenario: An approved slide is locked
  it("sends a slide approved again open first when its text changed", () => {
    const before = approved(deck());
    const after = withText(before, TITLE, "Outro");
    expect(nextSave(before, after)).toEqual([{ ...after[0], approved: false }]);
    expect(nextSave(before, before)).toEqual([]);
  });

  it("takes what the API stored unless it was changed meanwhile", () => {
    const api = new SlideEditorApi();
    const sent = withText(api.slides, TITLE, "Outro ");
    api.slides = withText(api.slides, TITLE, "Outro");
    expect(adopted(sent, sent, api.state())[0]?.texts.pt?.heading).toBe(
      "Outro ",
    );
    api.slides = withText(api.slides, TITLE, "Limpo");
    expect(adopted(sent, sent, api.state())[0]?.texts.pt?.heading).toBe(
      "Limpo",
    );
    const typedOn = withText(sent, TITLE, "Outro texto");
    expect(adopted(typedOn, sent, api.state())).toEqual(typedOn);
  });

  // Scenario: A text the studio corrects arrives while the person goes on
  it("takes a corrected text and keeps what was typed meanwhile", () => {
    const body = { ...TITLE, path: "body" };
    const api = new SlideEditorApi();
    const sent = withText(deck(), TITLE, "Siga @velho");
    api.slides = withText(sent, TITLE, "Siga @novo");
    const typedOn = withText(sent, body, "Mais ");
    expect(adopted(typedOn, sent, api.state())[0]?.texts.pt).toMatchObject({
      heading: "Siga @novo",
      body: "Mais ",
    });
    const added = typedOn.map((one) => ({
      ...one,
      lists: { features: ["0", "1", "2", "3"] },
    }));
    expect(adopted(added, sent, api.state())).toEqual(added);
  });
});

describe("putting slides together", () => {
  // Scenario: Someone else saved first
  it("keeps the newer texts that were not changed here", () => {
    const base = deck();
    const newer = approved(
      withText(base, { slide: 1, language: "pt", path: "body" }, "Dela"),
    );
    const [first, second] = onTopOf(newer, base, withText(base, TITLE, "Meu"));
    expect(first?.texts.pt).toMatchObject({ heading: "Meu", body: "Dela" });
    expect(first?.approved).toBe(false);
    expect(second?.approved).toBe(true);
    const sized = base.map((one) => ({ ...one, sizes: { pt: { body: 1 } } }));
    expect(onTopOf(newer, base, sized)[0]?.sizes).toEqual({ pt: { body: 1 } });
  });

  // Scenario: An earlier version
  it("opens only the slides an older version changes", () => {
    const now = approved(deck());
    const back = putBack(now, withText(deck(), TITLE, "Antes"));
    expect(back.map((one) => one.approved)).toEqual([false, true]);
    expect(putBack(now, [])).toEqual(now);
  });
});

describe("points", () => {
  // Scenario: A point that is half written leads to its empty text
  it("are never put in a list the slide does not have", () => {
    const slides = deck();
    const points = [{ from: null, icon: "eye" }];
    const list = "summary_points[1].body";
    expect(withArranged(slides, { slide: 1, list, points })).toEqual(slides);
    const added = withArranged(slides, { slide: 1, list: "added", points });
    expect(added[0]?.lists).toEqual({ added: ["eye"] });
  });
});

describe("the names of texts", () => {
  it.each([
    ["heading", { key: "title", number: 0 }],
    ["body", { key: "text", number: 0 }],
    ["features[1].body", { key: "pointText", number: 2 }],
    ["actions[0].title", { key: "action", number: 1 }],
    ["others[0].title", { key: "text", number: 1 }],
  ])("%s", (path, name) => {
    expect(textName(path)).toEqual(name);
  });

  it("quotes the words a check found, when it names them", () => {
    const issue = {
      code: "x",
      slide_index: 1,
      locale: null,
      field: null,
      blocking: true,
    };
    const said = (message: string): string => excerptOf({ ...issue, message });
    expect(said("Not allowed, or not in the source: 90%")).toBe("“90%”");
    expect(said("On your list of banned phrases: jornada")).toBe("“jornada”");
    expect(said("Too long")).toBe("");
  });
});

describe("the drawing", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("holds one slide a time, without scripts or files of other sites", () => {
    const drawn = takeApart(
      {
        revision: 1,
        page: '<html><head><script>x()</script><link rel="stylesheet" href="https://a.example"><style>b{}</style></head><body><ul><li><div class="s">um</div></li><li><div class="s">dois</div></li></ul><i>pé</i></body></html>',
        slide_selector: ".s",
        page_width: 10,
        page_height: 20,
        without_picture: [],
        without_own_picture: [],
        backgrounds: true,
        palette: [],
      },
      "@font-face{}",
    );
    expect(drawn.shell).not.toMatch(/script|link/);
    expect(drawn.shell).toContain("b{}");
    expect(drawn.shell).toContain("@font-face{}");
    expect(drawn.bodies).toEqual([
      '<ul><li><div class="s">um</div></li></ul><i>pé</i>',
      '<ul><li><div class="s">dois</div></li></ul><i>pé</i>',
    ]);
  });

  it("keeps a slide that stands alone", () => {
    const drawn = takeApart(
      {
        revision: 1,
        page: '<body><div class="s">um</div></body>',
        slide_selector: ".s",
        page_width: 1,
        page_height: 1,
        without_picture: [],
        without_own_picture: [],
        backgrounds: true,
        palette: [],
      },
      "",
    );
    expect(drawn.bodies).toEqual(['<div class="s">um</div>']);
  });

  it("brings the page's own fonts, with full addresses", () => {
    class FontRule {
      cssText = '@font-face { src: url("/_next/inter.woff2") }';
      style = { getPropertyValue: () => this.family };
      constructor(private readonly family: string) {}
    }
    vi.stubGlobal("CSSFontFaceRule", FontRule);
    const sheet = (href: string | null): unknown => ({
      href,
      cssRules: [new FontRule('"Inter"'), new FontRule("Other"), {}],
    });
    vi.spyOn(document, "styleSheets", "get").mockReturnValue([
      sheet(null),
      sheet(`${location.origin}/a.css`),
      sheet("https://other.example/b.css"),
    ] as unknown as StyleSheetList);
    const rule = `@font-face { src: url("${location.origin}/_next/inter.woff2") }`;
    expect(pageFonts()).toBe(`${rule}\n${rule}`);
  });
});

describe("small pictures", () => {
  // Scenario: The slide rail of the editor asks for small pictures
  it("asks for the small copy of slide pictures and leaves the rest", () => {
    const files = "/api/carousels/p1/editor/files";
    const page = [
      `<img src="${files}/images/slide_1.jpg?v=5-9">`,
      `<img src="${files}/images/chosen/0af3.webp?v=6-9">`,
      `<img src="${files}/images/avatar.png?v=7-9">`,
      '<img src="data:image/gif;base64,AA">',
    ].join("");
    const deckDrawn = takeApart(
      {
        revision: 0,
        page: `<body><div class="s">${page}</div></body>`,
        slide_selector: ".s",
        page_width: 1080,
        page_height: 1350,
        without_picture: [],
        without_own_picture: [],
        backgrounds: true,
        palette: [],
      },
      "",
    );

    const small = withSmallPictures(deckDrawn);

    const shown = new DOMParser().parseFromString(
      small.bodies[0] ?? "",
      "text/html",
    );
    const sources = [...shown.querySelectorAll("img")].map((each) =>
      each.getAttribute("src"),
    );
    expect(sources).toEqual([
      `${files}/images/slide_1.jpg?v=5-9&w=264`,
      `${files}/images/chosen/0af3.webp?v=6-9&w=264`,
      `${files}/images/avatar.png?v=7-9`,
      "data:image/gif;base64,AA",
    ]);
    expect({ ...small, bodies: [] }).toEqual({ ...deckDrawn, bodies: [] });
  });
});

describe("the texts in the drawing", () => {
  const CONTENT = {
    texts: { heading: "Um título" },
    names: () => "Título",
    selected: "heading",
    look: NO_LOOK,
    language: "pt",
    fonts: [],
    locked: false,
    fixed: false,
    moveName: "Mover",
  };

  function drawing(): {
    page: Document;
    actions: Parameters<typeof listen>[1];
  } {
    const page = document.implementation.createHTMLDocument();
    page.body.innerHTML =
      '<b data-edit="heading">Um <br>título</b><i>fora</i><u data-edit="tldr">x</u>';
    const made = {
      select: vi.fn(),
      choose: vi.fn(),
      type: vi.fn(),
      undo: vi.fn(),
      redo: vi.fn(),
      move: vi.fn(),
    };
    return { page, actions: () => ({ ...CONTENT, ...made }) };
  }

  it("leaves a text alone that only its line breaks differ in", () => {
    const { page } = drawing();
    const content = CONTENT;
    showContent(page, content);
    const heading = page.querySelector("b");
    expect(heading?.innerHTML).toBe("Um <br>título");
    expect(heading?.getAttribute("aria-label")).toBe("Título");
    expect(heading?.hasAttribute("data-selected")).toBe(true);
    showContent(page, { ...content, locked: true });
    expect(heading?.hasAttribute("role")).toBe(false);
  });

  // Scenario: Typing on the slide
  // Scenario: Work inside the drawn slide counts too
  it("counts what is done in it as activity on the page", () => {
    const { page, actions } = drawing();
    const active = vi.fn();
    const stops = [listenForActivity(active), listen(page, actions)];
    page.body.dispatchEvent(new MouseEvent("click"));
    page.body.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    page.body.dispatchEvent(new KeyboardEvent("keydown", { bubbles: true }));
    stops.forEach((stop) => stop());
    page.body.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    expect(active).toHaveBeenCalledTimes(2);
  });

  // Scenario: Enter while typing on a slide
  it("tells what is done in it until it is let go", () => {
    const { page, actions } = drawing();
    const stop = listen(page, actions);
    const done = actions();
    const heading = page.querySelector("b")!;
    const outside = page.querySelector("i")!;
    const send = (on: Element, event: Event): boolean =>
      on.dispatchEvent(event);
    send(heading, new MouseEvent("click", { bubbles: true }));
    send(outside, new MouseEvent("click", { bubbles: true }));
    expect(vi.mocked(done?.select ?? vi.fn()).mock.calls).toEqual([
      ["heading"],
      [null],
    ]);
    heading.dataset.shown = "Um **título**";
    send(heading, new FocusEvent("focusin", { bubbles: true }));
    expect(heading.innerHTML).toBe("Um **título**");
    send(heading, new FocusEvent("focusout", { bubbles: true }));
    expect(heading.innerHTML).toBe("Um <strong>título</strong>");
    for (const type of ["input", "focusin", "focusout"]) {
      send(outside, new Event(type, { bubbles: true }));
    }
    expect(done?.type).not.toHaveBeenCalled();
    const enter = new KeyboardEvent("keydown", {
      key: "Enter",
      bubbles: true,
      cancelable: true,
    });
    const letGo = vi.spyOn(heading, "blur");
    expect(send(heading, enter)).toBe(false);
    expect(letGo).not.toHaveBeenCalled();
    const chosen = new KeyboardEvent("keydown", {
      key: "Enter",
      isComposing: true,
      bubbles: true,
      cancelable: true,
    });
    expect(send(heading, chosen)).toBe(true);
    const escape = new KeyboardEvent("keydown", {
      key: "Escape",
      bubbles: true,
      cancelable: true,
    });
    expect(send(heading, escape)).toBe(false);
    expect(letGo).toHaveBeenCalledOnce();
    const letter = new KeyboardEvent("keydown", {
      key: "a",
      ctrlKey: true,
      bubbles: true,
      cancelable: true,
    });
    expect(send(heading, letter)).toBe(true);
    stop();
    send(heading, new Event("input", { bubbles: true }));
    expect(done?.type).not.toHaveBeenCalled();
  });
});
