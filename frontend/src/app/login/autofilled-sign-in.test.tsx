/** Gherkin: tests/features/autofilled-sign-in-ae0748.feature */
import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { hydrateRoot, type Root } from "react-dom/client";
import { renderToString } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { LoginForm } from "./login-form";
import { useLogin } from "./use-login";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
}));

const UNAUTHORIZED = 401;
let root: Root | undefined;

function SignIn(): React.ReactElement {
  return <LoginForm {...useLogin()} />;
}

const field = (label: RegExp): HTMLInputElement =>
  screen.getByLabelText<HTMLInputElement>(label);

/** The server's page, filled by the browser before React takes it over. */
async function openFilled(email: string, password: string): Promise<void> {
  const page = document.createElement("div");
  document.body.append(page);
  page.innerHTML = renderToString(<SignIn />);
  field(/email/i).value = email;
  field(/password/i).value = password;
  await act(async () => {
    root = hydrateRoot(page, <SignIn />);
    await Promise.resolve();
  });
}

afterEach(() => {
  act(() => root?.unmount());
  document.body.replaceChildren();
  vi.restoreAllMocks();
});

describe("a sign-in the browser filled in", () => {
  // Scenario: The browser fills the form before the page is ready
  // Scenario: What was filled in stays after a refusal
  it("sends what the fields show, and keeps it after a refusal", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response("{}", { status: UNAUTHORIZED }));
    await openFilled("ana@example.com", "a-saved-password");

    const form = field(/email/i).closest("form");
    fireEvent.submit(form!);

    await waitFor(() => expect(screen.getByRole("alert")).toBeVisible());
    const sent = fetchSpy.mock.calls[0]?.[1]?.body as string;
    expect(JSON.parse(sent)).toEqual({
      email: "ana@example.com",
      password: "a-saved-password",
    });
    expect(field(/email/i).value).toBe("ana@example.com");
    expect(field(/password/i).value).toBe("a-saved-password");
  });
});
