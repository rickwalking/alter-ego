/**
 * Gherkin: tests/features/item-colors-ae0763.feature
 * Gherkin: tests/features/closing-line-ae0763.feature
 * Gherkin: tests/features/studio-modes-ae0784.feature
 */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { PartColors } from "@/schemas/slide-look";
import { NO_LOOK } from "@/schemas/slide-look";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const RED = "#ff0000";
const NAVY = "#101040";
const ICON = "Icon or number";
const BOX = "Box or label";
let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const color = (name: string, value: string): void => {
  fireEvent.change(screen.getByLabelText(name), { target: { value } });
};
const drawn = (): Document =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/)
    .contentDocument!;
const itemStyle = (at: number, name: string): string | undefined =>
  [...drawn().querySelectorAll<HTMLElement>(".summary-item")][
    at
  ]?.style.getPropertyValue(name);
const savedParts = (parts: Record<string, PartColors>): Promise<void> =>
  waitFor(() => expect(api.slides[0]?.look.parts).toEqual(parts), PATIENT);

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  fireEvent.load(await screen.findByTitle(/type on a text to change it/));
  await waitFor(() => expect(drawn().body).toHaveTextContent("Quem recebe"));
}

function withPoints(parts: Record<string, PartColors> = {}): void {
  const slide = api.slides[0]!;
  const texts = {
    "summary_points[0].title": "Um",
    "summary_points[0].body": "a",
    "summary_points[1].title": "Dois",
    "summary_points[1].body": "b",
  };
  slide.lists = { summary_points: ["eye", "rocket"] };
  slide.texts = {
    pt: { ...slide.texts.pt, ...texts },
    en: { ...slide.texts.en, ...texts },
  };
  slide.look = { ...NO_LOOK, parts };
}

beforeEach(() => {
  api = new SlideEditorApi();
  api.drawsBoxes = true;
});

describe("the colours of one point", () => {
  // Scenario: Colour one point
  it("show on that point alone, are saved, and go away", async () => {
    withPoints();
    await open();
    await press("Change the colors of point 2");
    color(ICON, RED);
    color(BOX, NAVY);
    await waitFor(() => expect(itemStyle(1, "--accent")).toBe(RED));
    expect(itemStyle(1, "--item-bg")).toBe(NAVY);
    expect(itemStyle(0, "--accent")).toBe("");
    await savedParts({ "summary_points[1]": { accent: RED, boxes: NAVY } });

    await press(`Remove the color: ${ICON}`);
    await waitFor(() => expect(itemStyle(1, "--accent")).toBe(""));
    await press(`Remove the color: ${BOX}`);
    await savedParts({});
  });

  // Scenario: The colours go along
  it("go along when the point moves and when another is deleted", async () => {
    const own = { accent: RED, boxes: null };
    withPoints({ "summary_points[1]": own });
    await open();
    await press("Move point 2 up");
    await savedParts({ "summary_points[0]": own });
    await press("Delete point 1");
    await savedParts({});
  });

  // Scenario: Only what is drawn in a colour
  it("are not offered where nothing is drawn in a colour", async () => {
    withPoints();
    api.drawsBoxes = false;
    await open();
    expect(
      screen.getByRole("button", { name: "Change the icon of point 1" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Change the colors of point/ }),
    ).toBeNull();
  });

  // Scenario: Back to the template
  it("go when the look of the slide is taken back", async () => {
    withPoints({ "summary_points[1]": { accent: RED, boxes: null } });
    await open();
    await press("Look");
    await press("Back to the original");
    await savedParts({});
  });
});

describe("the source of a slide", () => {
  const sourced = (name: string): void => {
    const slide = api.slides[0]!;
    slide.texts = {
      pt: { ...slide.texts.pt, source_line: name },
      en: { ...slide.texts.en, source_line: "National Museum" },
    };
  };

  // Scenario: The source in the list of texts
  it("is changed like the other texts", async () => {
    sourced("Museu");
    await open();
    await press(/^Source/);
    const field = screen.getByRole("textbox", { name: "Text" });
    await userEvent.type(field, " Nacional");
    await waitFor(
      () => expect(api.slides[0]?.texts.pt?.source_line).toBe("Museu Nacional"),
      PATIENT,
    );
  });

  // Scenario: A source without a name
  it("is named by the page when it is empty", async () => {
    sourced("");
    api.found = [
      {
        code: "source_line_empty",
        message: "The source has no name",
        slide_index: 1,
        locale: "pt",
        field: "source_line",
        blocking: true,
      },
    ];
    await open();
    const checks = screen.getByRole("region", { name: "Before you approve" });
    expect(
      within(checks).getByText(/The source has no name/),
    ).toBeInTheDocument();
  });
});

describe("the closing line", () => {
  const closing = (line: string): void => {
    const slide = api.slides[0]!;
    slide.texts = {
      pt: { ...slide.texts.pt, closing_line: line },
      en: { ...slide.texts.en, closing_line: "Follow" },
    };
  };

  // Scenario: The closing line in the list of texts
  it("is changed like the other texts", async () => {
    closing("Siga @estudio");
    await open();
    await press(/^Closing line/);
    const field = screen.getByRole("textbox", { name: "Text" });
    await userEvent.clear(field);
    await waitFor(
      () => expect(api.slides[0]?.texts.pt?.closing_line).toBe(""),
      PATIENT,
    );
    expect(screen.getByRole("button", { name: /^Closing line/ })).toBeVisible();
    await userEvent.type(field, "Conte sua história");
    await waitFor(
      () =>
        expect(api.slides[0]?.texts.pt?.closing_line).toBe(
          "Conte sua história",
        ),
      PATIENT,
    );
  });

  // Scenario: An empty closing line
  it("is named by the page when it is empty", async () => {
    closing("");
    api.found = [
      {
        code: "closing_line_empty",
        message: "The closing line has no text",
        slide_index: 1,
        locale: "pt",
        field: "closing_line",
        blocking: true,
      },
    ];
    await open();
    const checks = screen.getByRole("region", { name: "Before you approve" });
    expect(
      within(checks).getByText(/The closing line is empty/),
    ).toBeInTheDocument();
  });
});
