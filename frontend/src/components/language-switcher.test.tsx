/** Gherkin: tests/features/language-links-ae0672.feature */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { LanguageSwitcher } from "./language-switcher";

const reload = vi.fn();
const realLocation = window.location;

/** Stand on an address; `reload` is not implemented by jsdom. */
function standOn(path: string): void {
  window.history.replaceState(null, "", path);
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { href: realLocation.href, reload },
  });
}

async function switchToPortuguese(): Promise<void> {
  render(<LanguageSwitcher currentLocale="en" variant="neon" />);
  await userEvent.click(screen.getByRole("button", { name: "PT" }));
}

beforeEach(() => reload.mockClear());
afterEach(() => {
  Object.defineProperty(window, "location", {
    configurable: true,
    value: realLocation,
  });
  window.history.replaceState(null, "", "/");
  document.cookie = "locale=; path=/; max-age=0";
});

describe("LanguageSwitcher", () => {
  // Scenario: Switching language after a shared link
  it("drops lang before it reloads the page", async () => {
    standOn("/book?lang=en&service=sprint");
    await switchToPortuguese();
    expect(realLocation.pathname + realLocation.search).toBe(
      "/book?service=sprint",
    );
    expect(document.cookie).toContain("locale=pt");
    expect(reload).toHaveBeenCalledOnce();
  });

  // Scenario: Content pages keep their own parameter
  it("leaves the content language of a post in the address", async () => {
    standOn("/blog/1?lang=en");
    await switchToPortuguese();
    expect(realLocation.search).toBe("?lang=en");
    expect(reload).toHaveBeenCalledOnce();
  });

  it("does nothing for the language already shown", async () => {
    standOn("/book?lang=en");
    render(<LanguageSwitcher currentLocale="en" />);
    await userEvent.click(screen.getByRole("button", { name: "EN" }));
    expect(realLocation.search).toBe("?lang=en");
    expect(reload).not.toHaveBeenCalled();
  });
});
