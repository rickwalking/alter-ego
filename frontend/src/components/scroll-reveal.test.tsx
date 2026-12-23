/**
 * ScrollReveal: content is readable without JavaScript, motion is optional.
 * Gherkin: tests/features/resilient-homepage-ae0671.feature
 */
import { act, render, screen } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ScrollReveal } from "@/components/scroll-reveal";

const CONTENT = "Section content";
const BELOW_FOLD_TOP = window.innerHeight + 100;
const ON_SCREEN_TOP = window.innerHeight - 10;

let notify: (entries: Partial<IntersectionObserverEntry>[]) => void;
let notifyPreference: () => void;
const observe = vi.fn();
const disconnect = vi.fn();

function entry(
  isIntersecting: boolean,
  top: number,
): Partial<IntersectionObserverEntry> {
  return { isIntersecting, boundingClientRect: new DOMRect(0, top, 100, 100) };
}

function deliver(...entries: Partial<IntersectionObserverEntry>[]): void {
  act(() => notify(entries));
}

function preferReducedMotion(matches: boolean): void {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: matches && query === "(prefers-reduced-motion: reduce)",
    addEventListener: (_type: string, listener: () => void) => {
      notifyPreference = listener;
    },
    removeEventListener: () => undefined,
  }));
}

function switchReducedMotion(matches: boolean): void {
  preferReducedMotion(matches);
  act(() => notifyPreference());
}

function renderSection(): HTMLElement {
  render(
    <ScrollReveal className="wrapper" delay={200}>
      {CONTENT}
    </ScrollReveal>,
  );
  return screen.getByText(CONTENT);
}

beforeEach(() => {
  vi.unstubAllGlobals();
  preferReducedMotion(false);
  vi.stubGlobal(
    "IntersectionObserver",
    class {
      constructor(callback: typeof notify) {
        notify = callback;
      }
      observe = observe;
      disconnect = disconnect;
    },
  );
});

describe("ScrollReveal (AE-0671)", () => {
  // Scenario: JavaScript is disabled
  it("renders visible server HTML with no motion styles", () => {
    const html = renderToString(<ScrollReveal>{CONTENT}</ScrollReveal>);

    expect(html).toBe(`<div>${CONTENT}</div>`);
  });

  // Scenario: Sections below the fold animate in on scroll
  it("hides a section below the fold and fades it in when it is reached", () => {
    const section = renderSection();
    expect(section).toHaveClass("wrapper");

    deliver(entry(false, BELOW_FOLD_TOP));
    expect(section).toHaveStyle({ opacity: "0" });
    expect(section.style.transition).toBe("");
    expect(disconnect).not.toHaveBeenCalled();

    deliver(entry(true, ON_SCREEN_TOP));
    expect(section).toHaveStyle({ opacity: "1" });
    expect(section.style.transition).toContain("200ms");
    expect(disconnect).toHaveBeenCalled();
  });

  // Scenario: A section already on screen is never hidden
  it.each([
    ["fully", true],
    ["only partly", false],
  ])("leaves a section that is %s on screen untouched", (_label, reached) => {
    const section = renderSection();

    deliver(entry(reached, ON_SCREEN_TOP));

    expect(section).not.toHaveAttribute("style");
    expect(disconnect).toHaveBeenCalled();
  });

  it("uses the latest position when several arrive together", () => {
    const section = renderSection();

    deliver(entry(false, BELOW_FOLD_TOP), entry(true, ON_SCREEN_TOP));

    expect(section).not.toHaveAttribute("style");
  });

  // Scenario: Reduced motion is on
  it("never hides or animates when reduced motion is preferred", () => {
    preferReducedMotion(true);

    const section = renderSection();

    expect(observe).not.toHaveBeenCalled();
    expect(section).not.toHaveAttribute("style");
  });

  it("follows the reduced motion preference while the page is open", () => {
    const section = renderSection();
    deliver(entry(false, BELOW_FOLD_TOP));
    expect(section).toHaveStyle({ opacity: "0" });

    switchReducedMotion(true);
    expect(section.style.cssText).toBe("");
    expect(disconnect).toHaveBeenCalledTimes(1);

    switchReducedMotion(false);
    expect(observe).toHaveBeenCalledTimes(2);
    deliver(entry(true, ON_SCREEN_TOP));
    expect(section).toHaveStyle({ opacity: "1" });
  });

  it("stops observing when it is unmounted", () => {
    const { unmount } = render(<ScrollReveal>{CONTENT}</ScrollReveal>);
    expect(disconnect).not.toHaveBeenCalled();

    unmount();

    expect(disconnect).toHaveBeenCalledTimes(1);
  });
});
