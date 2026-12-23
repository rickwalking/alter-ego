import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MarketingFooter } from "@/app/(public)/(marketing)/marketing-footer";

// Scenario: The marketing footer links the privacy policy
describe("MarketingFooter", () => {
  it.each([
    ["pt", "Privacidade", "/privacidade"],
    ["en", "Privacy", "/privacy"],
  ] as const)(
    "links the %s privacy policy next to the copyright",
    (locale, label, path) => {
      render(<MarketingFooter privacyLabel={label} locale={locale} />);

      expect(screen.getByText("© 2026 Pedro Marins")).toBeInTheDocument();
      expect(screen.getByRole("link", { name: label })).toHaveAttribute(
        "href",
        path,
      );
    },
  );
});
