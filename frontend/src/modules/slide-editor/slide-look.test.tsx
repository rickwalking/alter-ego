/** Gherkin: tests/features/slide-look-ae0740.feature */
import {
  act,
  fireEvent,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NO_LOOK, type SlideLook } from "@/schemas/slide-look";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { NEW_BACKDROP, PLAIN_TEXT } from "./look-constants";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const TITLE = "Quem recebe";
let api: SlideEditorApi;

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(button(name));
const frame = (): HTMLIFrameElement =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/);
const slider = (name: string): HTMLElement =>
  screen.getByRole("slider", { name });
const set = (field: HTMLElement, value: string): void => {
  fireEvent.change(field, { target: { value } });
};
const lookOf = (index = 1): SlideLook | undefined =>
  api.slides.find((slide) => slide.index === index)?.look;

/** Wait until the look of a slide is saved like this. */
const savedAs = (part: Partial<SlideLook>, index = 1): Promise<void> =>
  waitFor(() => expect(lookOf(index)).toMatchObject(part), PATIENT);

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await waitFor(() => expect(frame()).toBeInTheDocument());
  fireEvent.load(frame());
  await waitFor(() =>
    expect(frame().contentDocument?.body).toHaveTextContent(TITLE),
  );
}

async function openLook(): Promise<void> {
  await open();
  await press("Look");
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("the background", () => {
  // Scenario: A filter with one click
  it("saves a filter, and one undo takes it away", async () => {
    await openLook();
    await press("Black and white");
    expect(button("Black and white")).toHaveAttribute("aria-pressed", "true");
    await savedAs({
      backdrop: { ...NEW_BACKDROP, saturation: 0, contrast: 115 },
    });
    await press("Undo");
    expect(button("Original")).toHaveAttribute("aria-pressed", "true");
    await savedAs(NO_LOOK);
  });

  // Scenario: Moving a slider is one step
  it("undoes a whole drag at once", async () => {
    await openLook();
    ["110", "140", "180"].forEach((value) => set(slider("Zoom"), value));
    expect(slider("Zoom")).toHaveAttribute("aria-valuetext", "180%");
    await press("Undo");
    expect(slider("Zoom")).toHaveValue("100");
    expect(button("Undo")).toBeDisabled();
  });

  // Scenario: A background of colour
  it("puts a colour in the place of the picture", async () => {
    await openLook();
    await press("Color");
    expect(screen.queryByRole("slider", { name: "Zoom" })).toBeNull();
    await savedAs({ backdrop: { ...NEW_BACKDROP, source: "flat" } });
    await press("Gradient");
    set(screen.getByLabelText("Second color"), "#ff8800");
    await savedAs({
      backdrop: { ...NEW_BACKDROP, source: "gradient", color_to: "#ff8800" },
    });
  });

  // Scenario: A label above the title
  // Scenario: Back to the original
  it("writes a label in one language, and takes everything away", async () => {
    await openLook();
    set(screen.getByRole("textbox", { name: "Label text (PT)" }), "Notícia");
    await savedAs({ label: { pt: "Notícia", en: "", color: "#e11d2e" } });
    // Scenario: A label in one language
    expect(
      screen.getByText(/labelOnlyHere|No EN o slide|The EN slide/),
    ).toBeVisible();
    await press("From above");
    await press("Back to the original");
    await savedAs(NO_LOOK);
    expect(button("Back to the original")).toBeDisabled();
  });

  // Scenario: The same look on every slide
  it("goes to every slide, and an approved one is open again", async () => {
    api.slides = api.slides.map((slide) =>
      slide.index === 2
        ? {
            ...slide,
            approved: true,
            look: { ...NO_LOOK, backdrop: { ...NEW_BACKDROP, zoom: 150 } },
          }
        : slide,
    );
    await openLook();
    await press("Vivid");
    set(slider("Zoom"), "120");
    await press("Use on all slides");
    await savedAs(
      {
        backdrop: {
          ...NEW_BACKDROP,
          saturation: 145,
          contrast: 110,
          zoom: 150,
        },
      },
      2,
    );
    expect(api.slides[1]?.approved).toBe(false);
  });

  // Scenario: An approved slide before the final approval
  it("changes on an approved slide, which is a draft again", async () => {
    api.approveAll();
    await openLook();
    await press("Vivid");
    await savedAs({
      backdrop: { ...NEW_BACKDROP, saturation: 145, contrast: 110 },
    });
    expect(api.slides.map((slide) => slide.approved)).toEqual([false, true]);
  });

  // Scenario: A template that draws its own objects
  it("is not offered when the template has its own", async () => {
    api.backgrounds = false;
    await openLook();
    expect(screen.queryByRole("slider", { name: "Zoom" })).toBeNull();
    await press("Texts");
    await press(/^Title/);
    expect(
      screen.queryByRole("combobox", { name: "Letter weight" }),
    ).toBeNull();
    expect(button("Italic")).toBeEnabled();
  });
});

describe("the letters", () => {
  // Scenario: The letters of a text
  it("change for the whole text", async () => {
    await open();
    await press(/^Title/);
    set(screen.getByRole("combobox", { name: "Letter weight" }), "300");
    await press("Italic");
    await press("Center");
    set(screen.getByLabelText("Color"), "#ff0000");
    await savedAs({
      texts: {
        pt: {
          heading: {
            family: null,
            weight: 300,
            italic: true,
            align: "center",
            color: "#ff0000",
          },
        },
      },
    });
    await press("Remove the color: Color");
    await press("Center");
    await press("Italic");
    set(screen.getByRole("combobox", { name: "Letter weight" }), "");
    await savedAs({ texts: { pt: {} } });
  });

  // Scenario: Only some words
  it("change for the words that are selected", async () => {
    await open();
    await press(/^Title/);
    const field = screen.getByRole<HTMLTextAreaElement>("textbox", {
      name: "Text",
    });
    act(() => {
      field.focus();
      field.setSelectionRange(0, 4);
      fireEvent.select(field);
    });
    const style = await screen.findByRole("group", { name: "Text style" });
    await waitFor(() => expect(style).toHaveTextContent("Only: Quem"));
    await userEvent.click(within(style).getByRole("button", { name: "Bold" }));
    await savedAs({
      words: {
        pt: {
          heading: [
            { words: "Quem", nth: 1, bold: true, italic: null, color: null },
          ],
        },
      },
    });
  });
});

describe("texts that hardly show", () => {
  // Scenario: A text that hardly shows
  it("are told once the look is saved", async () => {
    api.unreadable = [1];
    await openLook();
    expect(screen.queryByText(/hardly shows/)).toBeNull();
    await press("Color");
    expect(
      await screen.findByText(
        /A text hardly shows on the background/,
        {},
        PATIENT,
      ),
    ).toBeInTheDocument();
  });

  it("are not looked for when only the slant changed", async () => {
    api.unreadable = [1];
    await open();
    await press(/^Title/);
    await press("Italic");
    await savedAs({
      texts: { pt: { heading: { ...PLAIN_TEXT, italic: true } } },
    });
    expect(screen.queryByText(/Checking that the texts/)).toBeNull();
    expect(screen.queryByText(/hardly shows/)).toBeNull();
  });
});
