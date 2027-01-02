/** Gherkin: tests/features/replies-and-flow-ae0826.feature */
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, expect, it, vi } from "vitest";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const REFUSED = 422;
let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await userEvent.click(await screen.findByRole("button", { name: /^Title/ }));
  await screen.findByRole("region", { name: "Ask Bia to change it" });
}

beforeEach(() => {
  api = new SlideEditorApi();
});

// Scenario: Asking about a text of an approved slide
it("offers to reopen an approved slide, and then asks", async () => {
  api.approveAll();
  await open();
  expect(
    screen.getByText(/^This slide is approved\. To ask Bia/),
  ).toBeVisible();
  expect(screen.queryByRole("button", { name: "Shorter" })).toBeNull();

  await press("Reopen slide");

  expect(screen.getByRole("textbox", { name: "What to change" })).toHaveFocus();
  await waitFor(() => expect(api.slides[0]?.approved).toBe(false));
  expect(api.slides[1]?.approved).toBe(true);
  await press("Shorter");
  await screen.findByRole("region", { name: /^Bia suggests/ });
  expect(api.asked).toHaveLength(1);
});

// Scenario: Asking about a text of a finished carousel
it("asks at once in a finished carousel", async () => {
  api.stage = "finished";
  api.approveAll();
  await open();
  expect(screen.queryByRole("button", { name: "Reopen slide" })).toBeNull();
  expect(screen.getByRole("button", { name: "Shorter" })).toBeEnabled();
});

// Scenario: The slide was approved by someone else meanwhile
it("says why when the request is refused for the approval", async () => {
  api.instead.reword = () =>
    HttpResponse.json(
      { detail: { code: "slide_locked", slide_index: 1, issues: [] } },
      { status: REFUSED },
    );
  await open();
  await press("Shorter");
  const told = await screen.findByText(/Reopen the slide and ask again\.$/);
  expect(told).toBeVisible();
  expect(screen.queryByText(/The request did not work/)).toBeNull();
});
