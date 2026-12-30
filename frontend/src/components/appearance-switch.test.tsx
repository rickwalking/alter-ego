/** Gherkin: tests/features/company-dark-mode-ae0800.feature */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderToString } from "react-dom/server";
import { afterEach, describe, expect, it } from "vitest";
import { AppearanceSwitch } from "@/components/appearance-switch";
import { DeploymentProvider } from "@/components/providers";
import type { Appearance } from "@/constants/theme";

function studio(personal: boolean, appearance?: Appearance) {
  return (
    <DeploymentProvider personal={personal} appearance={appearance}>
      <AppearanceSwitch />
      <AppearanceSwitch />
    </DeploymentProvider>
  );
}

function pressed(): string[] {
  return screen
    .getAllByRole("button", { pressed: true })
    .map((button) => button.textContent);
}

afterEach(() => {
  delete document.documentElement.dataset.appearance;
  document.cookie = "appearance=; path=/; max-age=0";
});

describe("the appearance switch", () => {
  // Scenario: A person chooses the dark look
  it("changes the page at once and remembers it", async () => {
    render(studio(false));
    expect(pressed()).toEqual(["Light", "Light"]);
    await userEvent.click(screen.getAllByRole("button", { name: "Dark" })[0]!);
    expect(document.documentElement.dataset.appearance).toBe("dark");
    expect(document.cookie).toContain("appearance=dark");
    expect(pressed()).toEqual(["Dark", "Dark"]);
  });

  // Scenario: The choice is remembered
  it("comes from the server with the chosen look pressed", () => {
    const page = new DOMParser().parseFromString(
      renderToString(studio(false, "system")),
      "text/html",
    );
    const on = page.querySelector('[aria-pressed="true"]');
    expect(on?.textContent).toBe("Automatic");
  });

  // Scenario: The personal studio stays as it is
  it("is not offered in the personal studio", () => {
    render(studio(true));
    expect(screen.queryByRole("button")).toBeNull();
  });
});
