/** Gherkin: tests/features/replies-and-flow-ae0826.feature */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const CHANGED_EN = "A <strong>brief</strong> fact.";

let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const suggestion = (): Promise<HTMLElement> =>
  screen.findByRole("region", { name: /^Bia suggests/ });

async function ask(text = /^Main text/): Promise<HTMLElement> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await press(text);
  await screen.findByRole("region", { name: /^Ask Bia/ });
  await press("Simpler");
  return suggestion();
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("a text in two languages", () => {
  // Scenario: Both languages change together
  it("changes in both, as one step to undo", async () => {
    api.suggestedOther = CHANGED_EN;
    const offered = await ask();
    expect(within(offered).getByText("In Portuguese")).toBeInTheDocument();
    expect(within(offered).getByText("In English")).toBeInTheDocument();
    expect(within(offered).getByText("brief")).toBeInTheDocument();
    expect(within(offered).queryByText(/stays as it is/)).toBeNull();

    await press("Use in both languages");
    await waitFor(() => expect(api.slides[0]?.texts.en?.body).toBe(CHANGED_EN));
    expect(api.slides[0]?.texts.pt?.body).toBe("Outras palavras");
    expect(api.saves).toHaveLength(1);

    await press("Undo");
    await waitFor(
      () => expect(api.slides[0]?.texts.pt?.body).toBe("Um **fato** curto."),
      { timeout: 4000 },
    );
    expect(api.slides[0]?.texts.en?.body).toBe(
      "A <strong>short</strong> fact.",
    );
  });

  // Scenario: One language stays as it is
  it("says when the other one stays", async () => {
    const offered = await ask();
    expect(
      within(offered).getByText(/^The English text stays as it is/),
    ).toBeInTheDocument();
    expect(within(offered).queryByText("In Portuguese")).toBeNull();
    await press("Use this");
    await waitFor(() =>
      expect(api.slides[0]?.texts.pt?.body).toBe("Outras palavras"),
    );
  });

  // Scenario: The other text changed meanwhile
  it("drops the suggestion when the other text changed", async () => {
    api.suggestedOther = CHANGED_EN;
    await ask();
    await press("en");
    fireEvent.change(screen.getByRole("textbox", { name: "Text" }), {
      target: { value: "Mine" },
    });
    await press("pt");
    expect(screen.queryByText("In English")).toBeNull();
  });
});

describe("a text that stands alone", () => {
  it("says nothing about another language when there is none", async () => {
    api.languages = ["pt"];
    const offered = await ask();
    expect(within(offered).queryByText(/stays as it is/)).toBeNull();
  });

  it("says nothing about an empty text in the other one", async () => {
    for (const one of api.slides) {
      one.texts.en = { ...one.texts.en, body: " " };
    }
    const offered = await ask();
    expect(within(offered).queryByText(/stays as it is/)).toBeNull();
  });
});
