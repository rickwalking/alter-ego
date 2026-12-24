/** Gherkin: tests/features/launch-homepage-ae0674.feature */
import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import { PublicMenu } from "@/components/layout/public-menu";

const OPEN = "Open menu";

function menu(): HTMLDetailsElement {
  return screen.getByTestId<HTMLDetailsElement>("public-menu");
}

// Scenario: The small-screen menu
describe("PublicMenu", () => {
  beforeEach(() => {
    render(
      <>
        <PublicMenu openLabel={OPEN} closeLabel="Close menu">
          <a href="#services">Services</a>
          <button type="button">PT</button>
        </PublicMenu>
        <button type="button">outside</button>
      </>,
    );
    menu().open = true;
  });

  it("closes when a link is chosen", () => {
    fireEvent.click(screen.getByRole("link", { name: "Services" }));
    expect(menu().open).toBe(false);
  });

  it("stays open for the other controls inside it", () => {
    fireEvent.click(screen.getByRole("button", { name: "PT" }));
    expect(menu().open).toBe(true);
  });

  it("closes on Escape and returns the focus to its button", () => {
    screen.getByRole("link", { name: "Services" }).focus();
    fireEvent.keyDown(screen.getByRole("link", { name: "Services" }), {
      key: "Escape",
    });
    expect(menu().open).toBe(false);
    expect(document.activeElement?.tagName).toBe("SUMMARY");
  });

  it("ignores other keys, and Escape when it is closed", () => {
    const link = screen.getByRole("link", { name: "Services" });
    fireEvent.keyDown(link, { key: "a" });
    expect(menu().open).toBe(true);
    menu().open = false;
    screen.getByRole("button", { name: "outside" }).focus();
    fireEvent.keyDown(link, { key: "Escape" });
    expect(document.activeElement).toHaveTextContent("outside");
  });

  it("closes when the focus leaves it, not when it moves inside it", () => {
    const link = screen.getByRole("link", { name: "Services" });
    fireEvent.blur(link, {
      relatedTarget: screen.getByRole("button", { name: "PT" }),
    });
    expect(menu().open).toBe(true);
    fireEvent.blur(link, { relatedTarget: null });
    expect(menu().open).toBe(true);
    fireEvent.blur(link, {
      relatedTarget: screen.getByRole("button", { name: "outside" }),
    });
    expect(menu().open).toBe(false);
  });
});
