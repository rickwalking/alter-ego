/** Gherkin: tests/features/slide-fonts-ae0756.feature */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { TextStyle } from "@/schemas/slide-look";
import { EDITED_PROJECT, FONTS, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const UNREACHABLE = 422;
let api: SlideEditorApi;

const frame = (): HTMLIFrameElement =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/);
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const select = (name: string): HTMLSelectElement =>
  screen.getByRole<HTMLSelectElement>("combobox", { name });
const choose = (name: string, value: string): void => {
  fireEvent.change(select(name), { target: { value } });
};
const offered = (name: string): string[] =>
  within(select(name))
    .getAllByRole<HTMLOptionElement>("option")
    .map(({ value }) => value);
const loaded = (): string[] =>
  [...(frame().contentDocument?.querySelectorAll("link") ?? [])].map(
    ({ href }) => href,
  );
const styleOf = (slide: number, path = "heading"): TextStyle | undefined =>
  api.slides[slide - 1]?.look.texts.pt?.[path];

async function openTitle(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await waitFor(() => expect(frame()).toBeInTheDocument());
  fireEvent.load(frame());
  await waitFor(() =>
    expect(frame().contentDocument?.body).toHaveTextContent("Quem recebe"),
  );
  await press(/^Title/);
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("the font of a text", () => {
  // Scenario: A font for one text
  it("is saved and loaded into the slide, and one undo takes it away", async () => {
    await openTitle();
    expect(loaded()).toEqual([]);
    choose("Font", "Inter");
    await waitFor(() => expect(styleOf(1)?.family).toBe("Inter"), PATIENT);
    expect(styleOf(1, "body")).toBeUndefined();
    await waitFor(() => expect(loaded()).toEqual([FONTS[0]?.address]), PATIENT);
    await press("Undo");
    expect(select("Font")).toHaveValue("");
    await waitFor(() => expect(styleOf(1)).toBeUndefined(), PATIENT);
  });

  // Scenario: Only what a family has is offered
  it("offers the weights and the italic the family has", async () => {
    await openTitle();
    choose("Letter weight", "300");
    await press("Italic");
    choose("Font", "Inter");
    expect(select("Letter weight")).toHaveValue("300");
    choose("Font", "Anton");
    expect(offered("Letter weight")).toEqual(["", "400"]);
    expect(select("Letter weight")).toHaveValue("");
    expect(screen.queryByRole("button", { name: "Italic" })).toBeNull();
    await waitFor(
      () =>
        expect(styleOf(1)).toMatchObject({
          family: "Anton",
          weight: null,
          italic: null,
        }),
      PATIENT,
    );
  });

  // Scenario: One font for the whole carousel
  it("goes to every text of every slide in both languages", async () => {
    api.slides = api.slides.map((slide) => ({ ...slide, approved: true }));
    await openTitle();
    choose("Font", "Inter");
    await press("Use in the whole carousel");
    await waitFor(() => expect(styleOf(2)?.family).toBe("Inter"), PATIENT);
    for (const { texts, look, approved } of api.slides) {
      expect(approved).toBe(false);
      for (const [language, all] of Object.entries(texts)) {
        for (const path of Object.keys(all)) {
          expect(look.texts[language]?.[path]?.family).toBe("Inter");
        }
      }
    }
  });

  // Scenario: The font does not come
  it("says why the files were not made", async () => {
    api.approveAll();
    api.instead.finish = () =>
      HttpResponse.json(
        {
          detail: { code: "fonts_unreachable", slide_index: null, issues: [] },
        },
        { status: UNREACHABLE },
      );
    await openTitle();
    await press(/^Finish/);
    expect(
      await screen.findByText(/The chosen font could not be loaded, so/),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Finish/ })).toBeEnabled();
  });

  // Scenario: The font does not come while the slides are saved
  it("says why the changes were not saved, and saves them again", async () => {
    await openTitle();
    api.instead.save = () =>
      HttpResponse.json(
        {
          detail: { code: "fonts_unreachable", slide_index: null, issues: [] },
        },
        { status: UNREACHABLE },
      );
    choose("Font", "Inter");
    expect(
      await screen.findByText(
        /font could not be loaded, so your last/,
        {},
        PATIENT,
      ),
    ).toBeInTheDocument();
    api.instead.save = undefined;
    await press("Save again");
    await waitFor(() => expect(styleOf(1)?.family).toBe("Inter"), PATIENT);
    expect(screen.queryByText(/so your last changes/)).toBeNull();
  });
});
