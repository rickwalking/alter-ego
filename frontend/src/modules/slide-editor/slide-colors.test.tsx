/** Gherkin: tests/features/slide-colors-ae0758.feature */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NO_LOOK, type SlideColors } from "@/schemas/slide-look";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { NO_COLORS, PALETTE_ID } from "./look-constants";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const RED = "#ff0000";
const BLUE = "#0000ff";
const TEXTS = "Texts";
const ACCENT = "Icons, numbers and highlights";
let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const color = (name: string, value: string): void => {
  fireEvent.change(screen.getByLabelText(name), { target: { value } });
};
const drawn = (): Document => {
  const frame = screen.getByTitle<HTMLIFrameElement>(
    /type on a text to change it/,
  );
  return frame.contentDocument!;
};
const slideStyle = (name: string): string | undefined =>
  drawn()
    .querySelector<HTMLElement>("[data-etiqueta-slide]")
    ?.style.getPropertyValue(name);
const savedAs = (colors: SlideColors | null, index = 1): Promise<void> =>
  waitFor(
    () => expect(api.slides[index - 1]?.look.colors ?? null).toEqual(colors),
    PATIENT,
  );

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  const frame = await screen.findByTitle(/type on a text to change it/);
  fireEvent.load(frame);
  await waitFor(() => expect(drawn().body).toHaveTextContent("Quem recebe"));
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("the colours of a slide", () => {
  // Scenario: A colour for the parts of a slide
  it("show at once, are saved, and go back to the template's", async () => {
    await open();
    await press("Look");
    color(TEXTS, RED);
    color(ACCENT, BLUE);
    await waitFor(() => expect(slideStyle("--ink")).toBe(RED));
    expect(slideStyle("--goiaba-funda")).toBe(BLUE);
    expect(slideStyle("--boxes")).toBe("");
    await savedAs({ ...NO_COLORS, text: RED, accent: BLUE });

    await press(`Remove the color: ${TEXTS}`);
    await waitFor(() => expect(slideStyle("--ink")).toBe(""));
    await press(`Remove the color: ${ACCENT}`);
    await savedAs(null);
  });

  // Scenario: The colours of a company's slide
  it("are offered with the ground where a slide has no picture", async () => {
    api.backgrounds = false;
    await open();
    await press("Look");
    expect(screen.queryByRole("button", { name: "Gradient" })).toBeNull();
    expect(screen.queryByRole("heading", { name: "Shade" })).toBeNull();
    color("Slide background", BLUE);
    await waitFor(() => expect(slideStyle("--ground")).toBe(BLUE));
    await savedAs({ ...NO_COLORS, ground: BLUE });
  });

  it("have no ground where there is a picture", async () => {
    await open();
    await press("Look");
    expect(screen.queryByLabelText("Slide background")).toBeNull();
    // Scenario: No colour chosen
    const boxes = screen.getByLabelText("Boxes and labels");
    expect(boxes).toHaveClass("opacity-0");
    expect(boxes.parentElement).toHaveClass("border-dashed");
    color("Boxes and labels", RED);
    expect(boxes).not.toHaveClass("opacity-0");
    expect(boxes.parentElement).not.toHaveClass("border-dashed");
  });

  // Scenario: The same colours on every slide
  it("go to every slide, and one undo takes them back", async () => {
    await open();
    await press("Look");
    color(ACCENT, RED);
    await press("Use on all slides");
    await savedAs({ ...NO_COLORS, accent: RED }, 2);
    await press("Undo");
    await savedAs(null, 2);
    await savedAs({ ...NO_COLORS, accent: RED });
  });
});

describe("the colours to choose from", () => {
  // Scenario: Colours to choose from
  it("are the template's and those already chosen, each once", async () => {
    api.palette = [RED, "#111111"];
    api.slides = api.slides.map((slide) => ({
      ...slide,
      look: { ...NO_LOOK, colors: { ...NO_COLORS, text: BLUE, accent: RED } },
    }));
    await open();
    await press("Look");
    await waitFor(() => {
      const offered = document.querySelectorAll<HTMLOptionElement>(
        `#${PALETTE_ID} option`,
      );
      expect([...offered].map(({ value }) => value)).toEqual([
        RED,
        "#111111",
        BLUE,
      ]);
    });
    expect(screen.getByLabelText(TEXTS)).toHaveAttribute("list", PALETTE_ID);
  });
});

describe("a text", () => {
  // Scenario: A font without waiting
  it("has its font and colour before it is saved", async () => {
    await open();
    api.instead.save = () => HttpResponse.error();
    await press(/^Title/);
    fireEvent.change(screen.getByRole("combobox", { name: "Font" }), {
      target: { value: "Inter" },
    });
    color("Color", RED);
    const title = drawn().querySelector<HTMLElement>('[data-edit="heading"]');
    await waitFor(() => expect(title?.style.fontFamily).toContain("Inter"));
    expect(title?.style.color).toBe("rgb(255, 0, 0)");
    expect(drawn().querySelector('link[href*="Inter"]')).not.toBeNull();
    expect(api.saves).toEqual([]);
  });
});
