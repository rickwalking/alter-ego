/** Gherkin: tests/features/replies-and-flow-ae0826.feature */
import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { SlideWork } from "@/schemas/slide-editor";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { otherLanguageOf } from "./lib/languages";
import { nextToApprove } from "./lib/slides";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

let api: SlideEditorApi;

const page = (turn?: string): React.ReactElement => (
  <SlideEditorPage
    projectId={EDITED_PROJECT}
    fontClassName="font"
    step={
      turn === undefined
        ? undefined
        : { status: null, drawing: [], turn, onDecided: vi.fn() }
    }
  />
);

async function open(
  turn?: string,
): Promise<ReturnType<typeof renderWithProviders>> {
  api.serve();
  const shown = renderWithProviders(page(turn));
  await screen.findByRole("button", { name: /^Title/ });
  return shown;
}

const title = (words: string): Promise<HTMLElement> =>
  screen.findByRole("button", { name: new RegExp(`^Title\\s*${words}`) });
const approve = (): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name: "Approve slide" }));

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("after an approval", () => {
  // Scenario: The next slide after an approval
  it("shows the next slide that waits, ready to approve", async () => {
    await open();
    await approve();
    expect(await title("O que a lei diz")).toBeVisible();
    expect(api.slides[0]?.approved).toBe(true);
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: "Approve slide" }),
      ).toHaveFocus(),
    );
    await approve();
    await waitFor(() => expect(api.slides[1]?.approved).toBe(true));
    expect(await title("O que a lei diz")).toBeVisible();
  });

  // Scenario: An approval that is refused
  it("stays on a slide that a check holds", async () => {
    const long = "Um título longo demais para caber aqui";
    api.saveElsewhere(1, long);
    await open();
    await approve();
    await screen.findByText(/Slide 1 was not approved/);
    expect(await title(long)).toBeVisible();
  });

  it("stays where the person went meanwhile", async () => {
    const [, second] = api.slides;
    if (second) {
      const texts = { ...second.texts, pt: { heading: "O terceiro" } };
      api.slides.push({ ...second, index: 3, texts });
    }
    await open();
    fireEvent.click(screen.getByRole("button", { name: "Approve slide" }));
    fireEvent.click(screen.getByRole("button", { name: /^Slide 3/ }));
    await waitFor(() => expect(api.slides[0]?.approved).toBe(true));
    await screen.findByRole("button", { name: "Slide 1: Approved" });
    expect(await title("O terceiro")).toBeVisible();
  });

  it("stays when the approval could not be saved", async () => {
    await open();
    api.instead.save = () => HttpResponse.error();
    await approve();
    await screen.findByText(/could not be saved/i);
    expect(await title("Quem recebe")).toBeVisible();
  });
});

describe("new texts from a change asked for elsewhere", () => {
  const rewrite = (): void => {
    api.basedOn = "second";
    api.saveElsewhere(1, "Reescrito");
  };

  // Scenario: New texts show by themselves
  it("show when the carousel went on", async () => {
    const { rerender } = await open("content:awaiting:1");
    rewrite();
    rerender(page("content:awaiting:2"));
    expect(await title("Reescrito")).toBeVisible();
  });

  // Scenario: New texts leave the person where they were
  it("open on the slide and the language the person had", async () => {
    const { rerender } = await open("content:awaiting:1");
    await userEvent.click(screen.getByRole("button", { name: /^Slide 2/ }));
    await userEvent.click(screen.getByRole("button", { name: "en" }));
    await title("O que a lei diz EN");
    api.basedOn = "second";
    api.saveElsewhere(2, "Reescrito");
    rerender(page("content:awaiting:2"));
    expect(await title("Reescrito EN")).toBeVisible();
  });

  // Scenario: The slide the person had open is gone
  it("open on the first slide when that one is gone", async () => {
    const { rerender } = await open("content:awaiting:1");
    await userEvent.click(screen.getByRole("button", { name: /^Slide 2/ }));
    await title("O que a lei diz");
    rewrite();
    api.slides.pop();
    rerender(page("content:awaiting:2"));
    expect(await title("Reescrito")).toBeVisible();
  });

  it("are not asked for while the carousel stands still", async () => {
    const { rerender } = await open("content:awaiting:1");
    rewrite();
    rerender(page("content:awaiting:1"));
    await act(() => Promise.resolve());
    expect(await title("Quem recebe")).toBeVisible();
  });

  it("do not take away what is being typed", async () => {
    const { rerender } = await open("content:awaiting:1");
    await userEvent.click(screen.getByRole("button", { name: /^Title/ }));
    const field = screen.getByRole("textbox", { name: "Text" });
    await userEvent.type(field, "!");
    rewrite();
    rerender(page("content:awaiting:2"));
    await screen.findByText(/^Someone else changed these slides/);
    expect(field).toHaveValue("Quem recebe!");
  });
});

const slide = (index: number, approved: boolean): SlideWork => ({
  index,
  approved,
  texts: { pt: { heading: "A" }, en: { heading: "B" } },
  sizes: {},
  look: {} as SlideWork["look"],
  lists: {},
});

describe("where to go and what else says the same", () => {
  it.each([
    [[false, false, false], 1, 2],
    [[false, true, false], 1, 3],
    [[false, true, true], 3, 1],
    [[true, true, true], 2, null],
    [[true, false, true], 2, null],
  ])("after %s at %i comes %s", (approved, index, next) => {
    const slides = approved.map((done, at) => slide(at + 1, done));
    expect(nextToApprove(slides, index)).toBe(next);
  });

  it("leaves published texts out", () => {
    const place = { slide: 1, language: "en", path: "heading" };
    const slides = [slide(1, false)];
    const open = { server: api.state(), slides };
    expect(otherLanguageOf(open, place)).toBe("pt");
    api.textsFinal = true;
    expect(otherLanguageOf({ server: api.state(), slides }, place)).toBeNull();
    expect(otherLanguageOf(open, { ...place, slide: 9 })).toBeNull();
  });
});
