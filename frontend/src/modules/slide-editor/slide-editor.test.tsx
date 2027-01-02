/** Gherkin: tests/features/edit-approved-slides-ae0755.feature, tests/features/slide-editor-ae0710.feature */
import {
  act,
  fireEvent,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

const push = vi.hoisted(() => vi.fn<(href: string) => void>());
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const SAVED = "All changes saved";
let api: SlideEditorApi;

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(button(name));
const frame = (): HTMLIFrameElement =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/);
const field = (): HTMLTextAreaElement =>
  screen.getByRole<HTMLTextAreaElement>("textbox", { name: "Text" });

/** A text on the slide, in the frame. */
function drawn(path = "heading"): HTMLElement {
  const found = frame().contentDocument?.querySelector<HTMLElement>(
    `[data-edit="${path}"]`,
  );
  if (!found) {
    throw new Error(`The slide does not show ${path}`);
  }
  return found;
}

const saved = (): Promise<HTMLElement> =>
  screen.findByText(SAVED, {}, { timeout: 4000 });

async function open(): Promise<{ unmount: () => void }> {
  api.serve();
  const page = renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await waitFor(() => expect(frame()).toBeInTheDocument());
  fireEvent.load(frame());
  await waitFor(() => expect(drawn()).toHaveTextContent("Quem recebe"));
  return page;
}

/** Open a text in the list beside the slide. */
const openText = (name = /^Title/): Promise<void> => press(name);

function typeBeside(text: string): void {
  fireEvent.change(field(), { target: { value: text } });
}

beforeEach(() => {
  api = new SlideEditorApi();
});

// Scenario: A title with marks
it("shows the title of the carousel without its marks", async () => {
  await open();
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
    /^Seguro de vida$/,
  );
});

describe("typing", () => {
  // Scenario: Typing on the slide
  it("shows the text beside the slide and saves it", async () => {
    await open();
    act(() => drawn().focus());
    expect(field()).toHaveValue("Quem recebe");
    drawn().textContent = "Quem recebe agora";
    fireEvent.input(drawn());
    expect(field()).toHaveValue("Quem recebe agora");
    expect(screen.getByText("Saving…")).toBeInTheDocument();
    await saved();
    expect(api.saves).toHaveLength(1);
    expect(api.saves[0]?.[0]?.texts.pt?.heading).toBe("Quem recebe agora");
  });

  // Scenario: Typing beside the slide
  it("draws what is typed at once, with its bold words", async () => {
    await open();
    await press(/^Main text/);
    typeBeside("Outro **ponto** aqui");
    expect(drawn("body").innerHTML).toBe("Outro <strong>ponto</strong> aqui");
    await press("en");
    await waitFor(() => expect(field()).toHaveValue("A **short** fact."));
    typeBeside("A **new** fact.");
    await saved();
    expect(api.slides[0]?.texts.en?.body).toBe("A <strong>new</strong> fact.");
    expect(api.slides[0]?.texts.pt?.body).toBe("Outro **ponto** aqui");
  });

  // Scenario: A redraw while typing
  it("keeps the caret when the saved slide is drawn", async () => {
    await open();
    act(() => drawn().focus());
    drawn().textContent = "Quem recebe já";
    fireEvent.input(drawn());
    const before = drawn();
    frame().contentDocument?.getSelection()?.collapse(before.firstChild, 5);
    await saved();
    await waitFor(() => expect(drawn()).not.toBe(before));
    const page = frame().contentDocument;
    expect(page?.activeElement).toBe(drawn());
    expect(page?.getSelection()?.focusOffset).toBe(5);
    expect(drawn()).toHaveTextContent("Quem recebe já");
  });

  // Scenario: Leaving while a change waits
  it("saves what is left when the page is left", async () => {
    const { unmount } = await open();
    await openText();
    typeBeside("Último texto");
    const leaving = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(leaving);
    expect(leaving.defaultPrevented).toBe(true);
    unmount();
    await waitFor(() =>
      expect(api.slides[0]?.texts.pt?.heading).toBe("Último texto"),
    );
  });
});

describe("undo and redo", () => {
  // Scenario: Undo and redo
  // Scenario: Larger and smaller
  it("covers a text, a size and an approval", async () => {
    api.slides = api.slides.map((one) => ({
      ...one,
      approved: one.index === 2,
    }));
    await open();
    expect(button("Undo")).toBeDisabled();
    await openText();
    typeBeside("Novo título");
    await press("Larger");
    await press("Approve slide");
    await saved();
    expect(api.slides[0]).toMatchObject({
      approved: true,
      sizes: { pt: { heading: 1 } },
    });

    await press("Undo");
    expect(button("Approve slide")).toBeInTheDocument();
    fireEvent.keyDown(document.body, { key: "z", ctrlKey: true });
    fireEvent.keyDown(drawn("body"), {
      key: "z",
      metaKey: true,
    });
    expect(field()).toHaveValue("Quem recebe");
    expect(button("Undo")).toBeDisabled();
    await saved();
    expect(api.slides[0]).toMatchObject({ approved: false, sizes: {} });
    expect(api.slides[0]?.sizes.pt?.heading).toBeUndefined();

    await press("Redo");
    expect(field()).toHaveValue("Novo título");
    fireEvent.keyDown(document.body, {
      key: "Z",
      ctrlKey: true,
      shiftKey: true,
    });
    fireEvent.keyDown(document.body, { key: "y", ctrlKey: true });
    expect(screen.queryByRole("button", { name: "Approve slide" })).toBeNull();
    expect(button("Redo")).toBeDisabled();
    await saved();
    expect(api.slides[0]).toMatchObject({
      approved: true,
      sizes: { pt: { heading: 1 } },
    });
  });

  // Scenario: Undo and redo
  it("changes the text that is being typed on the slide", async () => {
    await open();
    act(() => drawn().focus());
    drawn().textContent = "Quem recebe já";
    fireEvent.input(drawn());
    fireEvent.keyDown(drawn(), { key: "z", ctrlKey: true });
    expect(drawn()).toHaveTextContent(/^Quem recebe$/);
    expect(frame().contentDocument?.activeElement).toBe(drawn());
  });

  it("goes to the slide that a step changes", async () => {
    await open();
    await openText();
    typeBeside("Novo título");
    await press("Next slide");
    await waitFor(() => expect(drawn()).toHaveTextContent("O que a lei diz"));
    await press("Undo");
    await waitFor(() => expect(drawn()).toHaveTextContent("Quem recebe"));
    await press(/^Slide 2/);
    expect(button("Next slide")).toBeDisabled();
    await press("Previous slide");
    expect(button("Previous slide")).toBeDisabled();
  });
});

describe("sizes, languages and hidden texts", () => {
  it("draws the slide as large as its room", async () => {
    class Measured {
      constructor(private readonly tell: ResizeObserverCallback) {}
      observe(): void {
        const contentRect = { width: 1000, height: 675 };
        this.tell(
          [{ contentRect } as ResizeObserverEntry],
          this as unknown as ResizeObserver,
        );
        this.tell([], this as unknown as ResizeObserver);
      }
      disconnect(): void {
        this.tell([], this as unknown as ResizeObserver);
      }
    }
    vi.stubGlobal("ResizeObserver", Measured);
    await open();
    const slide = frame().contentDocument?.querySelector(".slide");
    const shape = { left: 40, top: 20, width: 1080, height: 1350 } as DOMRect;
    vi.spyOn(
      Object.getPrototypeOf(slide) as Element,
      "getBoundingClientRect",
    ).mockReturnValue(shape);
    fireEvent.load(frame());
    await waitFor(() =>
      expect(frame()).toHaveStyle({
        transform: "scale(0.5) translate(-40px, -20px)",
      }),
    );
    expect(frame().parentElement).toHaveStyle({ width: "540px" });
    vi.unstubAllGlobals();
  });

  // Scenario: Larger and smaller
  it("stops at the last step", async () => {
    await open();
    await openText();
    await press("Smaller");
    await press("Smaller");
    await press("Smaller");
    expect(button("Smaller")).toBeDisabled();
    await saved();
    expect(api.slides[0]?.sizes.pt).toEqual({ heading: -3 });
  });

  // Scenario: The other language
  it("shows one language only when there is one", async () => {
    api.languages = ["pt"];
    await open();
    expect(
      screen.queryByRole("group", { name: "Language of the slides" }),
    ).toBe(null);
  });

  // Scenario: A text the slide does not show
  it("names a text the slide leaves out", async () => {
    await open();
    expect(
      button(/^Step 1 \(not shown on this slide\)\s*Empty$/),
    ).toBeInTheDocument();
  });
});

describe("saving", () => {
  // Scenario: A save that does not work
  // Scenario: Leaving with a change that could not be saved
  it("keeps a change that could not be saved and asks before leaving", async () => {
    await open();
    api.instead.save = () => HttpResponse.error();
    await openText();
    typeBeside("Sem rede");
    await screen.findByText(/could not be saved/, {}, { timeout: 4000 });
    expect(field()).toHaveValue("Sem rede");

    fireEvent.click(screen.getByRole("link", { name: /Carousel/ }));
    const dialog = screen.getByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Stay" }));
    expect(push).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("link", { name: /Carousel/ }));
    await press("Leave");
    expect(push).toHaveBeenCalledWith(
      DASHBOARD_ROUTES.CREATE_WORKSPACE(EDITED_PROJECT),
    );

    delete api.instead.save;
    await press("Save again");
    await saved();
    expect(api.slides[0]?.texts.pt?.heading).toBe("Sem rede");
  });

  // Scenario: The connection returns
  it("saves by itself when the connection returns", async () => {
    await open();
    api.instead.save = () => HttpResponse.error();
    await openText();
    typeBeside("Sem rede");
    await screen.findByText(/could not be saved/, {}, { timeout: 4000 });
    delete api.instead.save;
    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    await saved();
    expect(api.slides[0]?.texts.pt?.heading).toBe("Sem rede");
    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    expect(api.saves).toHaveLength(1);
  });

  // Scenario: Someone else saved first
  it("loads the newer slides when the person chooses them", async () => {
    await open();
    api.saveElsewhere(1, "Dela");
    await openText();
    typeBeside("Meu");
    await screen.findByText(/Someone else changed/, {}, { timeout: 4000 });
    expect(field()).toHaveValue("Meu");
    expect(api.slides[0]?.texts.pt?.heading).toBe("Dela");
    api.instead.open = () => HttpResponse.error();
    await press("Load the newer slides");
    expect(field()).toHaveValue("Meu");
    delete api.instead.open;
    await press("Load the newer slides");
    await waitFor(() => expect(field()).toHaveValue("Dela"));
    await press("Undo");
    expect(field()).toHaveValue("Meu");
  });

  // Scenario: Someone else saved first
  it("puts the own changes on top when the person chooses that", async () => {
    await open();
    api.saveElsewhere(2, "Dela");
    await openText();
    typeBeside("Meu");
    await screen.findByText(/Someone else changed/, {}, { timeout: 4000 });
    await press("Put my changes on top");
    await waitFor(
      () =>
        expect(api.slides.map((one) => one.texts.pt?.heading)).toEqual([
          "Meu",
          "Dela",
        ]),
      { timeout: 4000 },
    );
  });
});

describe("approving", () => {
  // Scenario: Approving a slide with something to fix
  it("says which text to fix and stays open", async () => {
    await open();
    await openText();
    typeBeside("Descubra tudo o que ninguém conta sobre isso");
    expect(screen.getByText("44 of 30")).toBeInTheDocument();
    await press("Approve slide");
    await screen.findByText(/Slide 1 was not approved/);
    expect(button("Approve slide")).toBeInTheDocument();
    await saved();
    expect(
      screen.getByText(/This phrase is blocked.*“descubra tudo”/),
    ).toBeInTheDocument();
    expect(button(/^Slide 1: 1 to fix/)).toBeInTheDocument();
    await press(/^Title/);
    await press("en");
    await press("Go to the text");
    expect(field()).toHaveValue("Descubra tudo o que ninguém conta sobre isso");
    typeBeside("Curto");
    await waitFor(() =>
      expect(screen.queryByText(/was not approved/)).toBeNull(),
    );
  });

  // Scenario: An approved slide before the final approval
  it("asks for the approval again when an approved slide changes", async () => {
    api.approveAll();
    await open();
    expect(screen.queryByRole("button", { name: "Approve slide" })).toBeNull();
    await openText();
    await press("Larger");
    expect(button("Approve slide")).toBeInTheDocument();
    await press("Undo");
    expect(screen.queryByRole("button", { name: "Approve slide" })).toBeNull();
    expect(drawn()).toHaveAttribute("contenteditable");
    typeBeside("Outro");
    await press("Approve slide");
    await saved();
    expect(api.slides[0]).toMatchObject({ approved: true });
    expect(api.slides[0]?.texts.pt?.heading).toBe("Outro");
  });
});

describe("versions", () => {
  beforeEach(() => {
    api.versions = [
      {
        number: 1,
        kind: "start",
        saved_at: "2026-12-25T10:00:00Z",
        saved_by: "Ana",
        slides: api.slides.map((one) => ({
          ...one,
          texts: { ...one.texts, pt: { heading: "Antes", body: "x" } },
        })),
      },
    ];
  });

  // Scenario: An earlier version
  it("shows a version and puts it back", async () => {
    await open();
    await press("Versions");
    const dialog = screen.getByRole("dialog");
    expect(await within(dialog).findByText(/Ana/)).toHaveTextContent(
      "Before the first change · Ana",
    );
    await press(/^See the version/);
    await screen.findByText(/You are looking at the version/);
    await waitFor(() => expect(drawn()).toHaveTextContent("Antes"));
    expect(button("Undo")).toBeDisabled();
    await press("Back to my slides");
    await waitFor(() => expect(drawn()).toHaveTextContent("Quem recebe"));

    await press("Versions");
    await screen.findByText(/Ana/);
    await press(/^See the version/);
    await press("Put it back");
    await waitFor(
      () => expect(api.slides[1]?.texts.pt?.heading).toBe("Antes"),
      { timeout: 4000 },
    );
    await press("Undo");
    await waitFor(() => expect(drawn()).toHaveTextContent("Quem recebe"));
  });

  // Scenario: Two versions of the same minute
  it("names two versions of the same minute apart", async () => {
    const [first] = api.versions;
    if (!first) {
      throw new Error("The API has no version");
    }
    api.versions = [
      { ...first, number: 1, saved_at: "2026-12-26T07:45:10Z" },
      { ...first, number: 2, saved_at: "2026-12-26T07:45:40Z" },
    ];
    await open();
    await press("Versions");
    const names = (
      await screen.findAllByRole("button", { name: /^See the version/ })
    ).map((each) => each.getAttribute("aria-label"));
    expect(new Set(names).size).toBe(2);
    expect(names[0]).toContain("(Before the first change)");
  });

  it("says when there is none and when they cannot be read", async () => {
    api.versions = [];
    await open();
    await press("Versions");
    await screen.findByText(/No version is kept yet/);
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    api.instead.versions = () => HttpResponse.json({}, { status: 500 });
    await press("Versions");
    expect(await screen.findByText(/could not be read/)).toBeInTheDocument();
  });

  it("says when one version cannot be read", async () => {
    api.instead.version = () => HttpResponse.json({}, { status: 500 });
    await open();
    await press("Versions");
    await userEvent.click(
      await screen.findByRole("button", { name: /^See the version/ }),
    );
    expect(await screen.findByText(/could not be read/)).toBeInTheDocument();
  });
});
