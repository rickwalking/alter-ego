/** Gherkin: tests/features/linkedin-direct-ae0753.feature */
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import { LinkedInReturn } from "./linkedin-return";

vi.unmock("next-intl");
const push = vi.hoisted(() => vi.fn());
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

function serve(answer: Response) {
  const fetched = vi.fn((_input: string | URL, _init?: RequestInit) =>
    Promise.resolve(answer),
  );
  vi.stubGlobal("fetch", fetched);
  return fetched;
}

beforeEach(() => {
  vi.spyOn(console, "error").mockImplementation(() => undefined);
  window.history.replaceState(null, "", "/connect/linkedin?code=c1&state=s1");
});

afterEach(() => {
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
  push.mockClear();
});

// Scenario: A person comes back from LinkedIn
it("hands the code over once and leads back", async () => {
  window.sessionStorage.setItem("linkedin-return", "/dashboard/create/p1");
  const fetched = serve(
    Response.json({
      name: "Ana Prado",
      ends_at: "2027-02-20T12:00:00Z",
      ended: false,
      ends_soon: false,
    }),
  );
  const { rerender } = render(<LinkedInReturn code="c1" state="s1" />);
  expect(
    await screen.findByText("The profile of Ana Prado is connected."),
  ).toBeVisible();
  rerender(<LinkedInReturn code="c1" state="s1" />);
  expect(fetched).toHaveBeenCalledTimes(1);
  const init = fetched.mock.calls[0]?.[1];
  expect(init?.method).toBe("PUT");
  expect(init?.body).toBe(JSON.stringify({ code: "c1", state: "s1" }));
  expect(window.location.search).toBe("");
  fireEvent.click(screen.getByRole("button", { name: "Back to the carousel" }));
  expect(push).toHaveBeenCalledWith("/dashboard/create/p1");
});

// Scenario: A person said no on LinkedIn
it("connects nothing without a code", () => {
  window.sessionStorage.setItem("linkedin-return", "https://evil.test/");
  const fetched = serve(Response.json({}));
  render(<LinkedInReturn code={null} state="s1" />);
  expect(screen.getByText(/^Nothing was connected/)).toBeVisible();
  expect(fetched).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Back to the carousel" }));
  expect(push).toHaveBeenCalledWith("/dashboard/create");
});

// Scenario: The return no longer counts
it("says that the return no longer counts", async () => {
  serve(Response.json({ detail: "state_invalid" }, { status: 409 }));
  render(<LinkedInReturn code="c1" state="s1" />);
  expect(await screen.findByText(/no longer counts/)).toBeVisible();
  expect(
    screen.getByRole("button", { name: "Back to the carousel" }),
  ).toBeEnabled();
});
