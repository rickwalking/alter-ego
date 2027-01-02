/** Gherkin: tests/features/slide-points-ae0759.feature */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { SlideWork } from "@/schemas/slide-editor";
import { NO_LOOK } from "@/schemas/slide-look";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { PLAIN_TEXT } from "./look-constants";
import { withPoints } from "./lib/points";
import { onTopOf, sameContent, withPublished } from "./lib/slides";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const LIST = "summary_points";
const BIG = { ...PLAIN_TEXT, italic: true };
let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));

function pointed(titles: string[]): SlideWork {
  const words = (suffix: string): Record<string, string> =>
    Object.fromEntries([
      ["heading", `Resumo${suffix}`],
      ...titles.flatMap((title, at) => [
        [`${LIST}[${at}].title`, title + suffix],
        [`${LIST}[${at}].body`, `Texto ${title}${suffix}`],
      ]),
    ]) as Record<string, string>;
  return {
    index: 1,
    texts: { pt: words(""), en: words(" EN") },
    sizes: {},
    approved: false,
    look: NO_LOOK,
    lists: { [LIST]: titles.map(() => "eye") },
  };
}

/** The same slide, limits included, where every point has a label. */
function labelled(names: string[]): SlideWork {
  const slide = pointed(names);
  const texts = Object.fromEntries(
    Object.entries({ pt: "", en: " EN" }).map(([language, suffix]) => [
      language,
      {
        ...slide.texts[language],
        ...Object.fromEntries(
          names.map((name, at) => [
            `${LIST}[${at}].label`,
            `label ${name}${suffix}`,
          ]),
        ),
      },
    ]),
  );
  return { ...slide, texts };
}

const titles = (language = "pt"): (string | undefined)[] => {
  const slide = api.slides[0];
  return (slide?.lists[LIST] ?? []).map(
    (_icon, at) => slide?.texts[language]?.[`${LIST}[${at}].title`],
  );
};
const saved = (expected: string[], language = "pt"): Promise<void> =>
  waitFor(() => expect(titles(language)).toEqual(expected), PATIENT);

async function open(...points: string[]): Promise<void> {
  const first = api.drawsLabels ? labelled(points) : pointed(points);
  api.slides = [first, ...api.slides.slice(1)];
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  fireEvent.load(await screen.findByTitle(/type on a text to change it/));
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("the points of a slide", () => {
  // Scenario: Adding a point
  it("get a new one, up to as many as the slide shows", async () => {
    await open("A", "B", "C");
    await press("Add a point");
    await saved(["A", "B", "C", ""]);
    expect(titles("en")).toEqual(["A EN", "B EN", "C EN", ""]);
    expect(api.slides[0]?.lists[LIST]).toEqual(["eye", "eye", "eye", "eye"]);
    const box = await screen.findByRole("textbox", { name: "Text" });
    expect(box).toHaveFocus();
    await userEvent.type(box, "D");
    await saved(["A", "B", "C", "D"]);
    expect(screen.getByRole("button", { name: "Add a point" })).toBeDisabled();
    expect(screen.getByText("The slide shows up to 4 points.")).toBeVisible();
  });

  // Scenario: A point that waits for its other language
  it("are written in the other language instead of added again", async () => {
    await open("A", "B");
    await press("Add a point");
    await userEvent.type(
      await screen.findByRole("textbox", { name: "Text" }),
      "C",
    );
    await saved(["A", "B", "C"]);
    await press("en");
    await press("Add a point");
    await userEvent.type(
      await screen.findByRole("textbox", { name: "Text" }),
      "C EN",
    );
    await saved(["A EN", "B EN", "C EN"], "en");
    expect(titles()).toEqual(["A", "B", "C"]);
    expect(screen.getByText(/write its text in both/)).toBeVisible();
  });

  // Scenario: A summary without points
  it("start with one where there was none", async () => {
    await open();
    await press("Add a point");
    await saved([""]);
    const point = screen.getByRole("region", { name: "Point 1" });
    expect(within(point).getByRole("button", { name: /^Text/ })).toBeVisible();
    expect(within(point).queryByText(/not shown/)).toBeNull();
    expect(api.slides[0]?.lists[LIST]).toEqual(["circle-check"]);
  });

  // Scenario: Moving a point
  it("change places, and undo puts them back", async () => {
    await open("A", "B", "C");
    expect(
      screen.getByRole("button", { name: "Move point 1 up" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Move point 3 down" }),
    ).toBeDisabled();
    await press("Move point 3 up");
    await saved(["A", "C", "B"]);
    expect(titles("en")).toEqual(["A EN", "C EN", "B EN"]);
    await press("Move point 1 down");
    await saved(["C", "A", "B"]);
    await press("Undo");
    await saved(["A", "C", "B"]);
  });

  // Scenario: Deleting a point
  it("are deleted, and undo brings them back", async () => {
    await open("A", "B", "C");
    await press("Delete point 1");
    await saved(["B", "C"]);
    expect(api.slides[0]?.texts.pt).not.toHaveProperty([`${LIST}[2].title`]);
    await press("Undo");
    await saved(["A", "B", "C"]);
  });

  // Scenario: Choosing an icon
  it("have an icon of their own", async () => {
    await open("A", "B");
    await press("Change the icon of point 2");
    const icons = screen.getByRole("group", { name: "Choose an icon" });
    expect(within(icons).getByRole("button", { name: "Eye" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await userEvent.click(
      within(icons).getByRole("button", { name: "Rocket" }),
    );
    await waitFor(
      () => expect(api.slides[0]?.lists[LIST]).toEqual(["eye", "rocket"]),
      PATIENT,
    );
    expect(screen.queryByRole("group", { name: "Choose an icon" })).toBeNull();
    expect(titles()).toEqual(["A", "B"]);
  });

  // Scenario: A handwritten label
  it("take their label along, and a new one starts without", async () => {
    api.drawsLabels = true;
    await open("A", "B", "C");
    const label = (number: number): HTMLElement =>
      within(screen.getByRole("region", { name: `Point ${number}` })).getByRole(
        "textbox",
        { name: /^Label/ },
      );
    await waitFor(() => expect(label(1)).toHaveValue("label A"));
    await press("Move point 3 up");
    expect(label(2)).toHaveValue("label C");
    await press("Delete point 1");
    await press("Add a point");
    expect(label(3)).toHaveValue("");
    await userEvent.type(label(3), "a very long label indeed");
    expect(screen.getByText("24 of 18")).toBeVisible();
    await waitFor(
      () =>
        expect(api.slides[0]?.texts.pt?.[`${LIST}[2].label`]).toBe(
          "a very long label indeed",
        ),
      PATIENT,
    );
    expect(api.slides[0]?.texts.en).toMatchObject({
      [`${LIST}[0].label`]: "label C EN",
      [`${LIST}[2].label`]: "",
    });
  });

  // Scenario: A handwritten label
  it("offer no label where the slide draws none", async () => {
    api.drawsLabels = false;
    await open("A", "B");
    await screen.findByRole("button", { name: "Delete point 1" });
    expect(screen.queryByRole("textbox", { name: /^Label/ })).toBeNull();
  });

  // Scenario: A template without icons
  it("offer no icon where the slide shows none", async () => {
    api.drawsIcons = false;
    await open("A", "B");
    await screen.findByRole("button", { name: "Delete point 1" });
    expect(
      screen.queryByRole("button", { name: /Change the icon/ }),
    ).toBeNull();
  });

  // Scenario: Published texts
  it("stay where the texts are published", async () => {
    api.textsFinal = true;
    api.stage = "finished";
    await open("A", "B");
    expect(screen.queryByRole("button", { name: "Add a point" })).toBeNull();
    for (const name of ["Move point 2 up", "Delete point 1"]) {
      expect(screen.getByRole("button", { name })).toBeDisabled();
    }
    expect(
      screen.getByRole("button", { name: "Change the icon of point 1" }),
    ).toBeEnabled();
  });
});

describe("points that go somewhere else", () => {
  // Scenario: Moving a point
  it("take their sizes and styles along", () => {
    const styled: SlideWork = {
      ...pointed(["A", "B"]),
      sizes: { pt: { heading: 1, [`${LIST}[1].title`]: 2 } },
      look: {
        ...NO_LOOK,
        texts: { en: { [`${LIST}[1].body`]: BIG } },
        words: { pt: { [`${LIST}[0].title`]: [] } },
      },
    };
    const after = withPoints(styled, LIST, [
      { from: 1, icon: "eye" },
      { from: 0, icon: "eye" },
    ]);
    expect(after.sizes.pt).toEqual({ heading: 1, [`${LIST}[0].title`]: 2 });
    expect(after.look.texts.en).toEqual({ [`${LIST}[0].body`]: BIG });
    expect(after.look.words.pt).toEqual({ [`${LIST}[1].title`]: [] });
    expect(sameContent(styled, after)).toBe(false);
  });

  it("leave a language without texts empty", () => {
    const only = { ...pointed(["A"]), texts: { pt: { heading: "x" }, en: {} } };
    const after = withPoints(only, LIST, [{ from: null, icon: "" }]);
    expect(after.texts.en).toEqual({});
    expect(after.texts.pt).toHaveProperty([`${LIST}[0].title`], "");
  });

  // Scenario: Someone else saved first
  it("are the ones made here when both changed them", () => {
    const base = pointed(["A", "B"]);
    const mine = withPoints(base, LIST, [{ from: 1, icon: "eye" }]);
    const theirs = { ...base, texts: { ...base.texts, pt: { heading: "Z" } } };
    expect(onTopOf([theirs], [base], [mine])).toEqual([mine]);
    expect(onTopOf([mine], [base], [base])).toEqual([mine]);
  });

  // Scenario: Published texts
  it("come back with the published texts", () => {
    const base = pointed(["A", "B"]);
    const mine = withPoints(base, LIST, [{ from: 1, icon: "eye" }]);
    const state = {
      ...api.state(),
      slides: [
        {
          ...base,
          slide_type: "summary",
          changed: false,
          limits: {},
          published: base.texts.pt ?? {},
        },
      ],
    };
    expect(withPublished(state, [mine])).toEqual([base]);
  });
});
