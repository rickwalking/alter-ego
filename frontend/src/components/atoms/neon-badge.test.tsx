import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { NeonBadge } from "@/components/atoms/neon-badge";
import { BADGE_COLORS, type NeonBadgeVariant } from "@/schemas/neon-badge";

const VARIANTS: NeonBadgeVariant[] = [
  "cyan",
  "magenta",
  "teal",
  "amber",
  "green",
  "red",
];

describe("NeonBadge Component", () => {
  describe("When each neon variant is rendered", () => {
    it.each(VARIANTS)(
      "Then variant %s should apply matching colors",
      (variant) => {
        render(<NeonBadge variant={variant}>{variant}</NeonBadge>);
        const badge = screen.getByText(variant);
        expect(badge).toHaveStyle({
          color: BADGE_COLORS[variant].text,
          background: BADGE_COLORS[variant].bg,
        });
      },
    );
  });

  describe("When dot prop is true", () => {
    // Scenario: Dot indicator renders when enabled
    it("Then a dot indicator should be rendered", () => {
      const { container } = render(
        <NeonBadge variant="green" dot>
          Live
        </NeonBadge>,
      );
      expect(
        container.querySelector('[aria-hidden="true"]'),
      ).toBeInTheDocument();
    });

    it("Then the dot should use the variant text color", () => {
      const { container } = render(
        <NeonBadge variant="green" dot>
          Live
        </NeonBadge>,
      );
      const dot = container.querySelector('[aria-hidden="true"]');
      expect(dot).toHaveStyle({ background: BADGE_COLORS.green.text });
    });
  });

  describe("When pulse prop is true", () => {
    // Scenario: a live state animates the dot, reduced-motion safe
    it("Then a dot renders even without dot, and it animates", () => {
      const { container } = render(
        <NeonBadge variant="cyan" pulse>
          Active
        </NeonBadge>,
      );
      const dot = container.querySelector('[aria-hidden="true"]');
      expect(dot).toBeInTheDocument();
      expect(dot).toHaveClass("animate-pulse");
      expect(dot).toHaveClass("motion-reduce:animate-none");
    });

    it("Then a non-pulsing dot does not animate", () => {
      const { container } = render(
        <NeonBadge variant="cyan" dot>
          Idle
        </NeonBadge>,
      );
      expect(container.querySelector(".animate-pulse")).toBeNull();
    });
  });

  describe("When outline prop is true", () => {
    it("Then background should be transparent", () => {
      render(
        <NeonBadge variant="cyan" outline>
          Outline
        </NeonBadge>,
      );
      expect(screen.getByText("Outline")).toHaveStyle({
        background: "transparent",
      });
    });

    it("Then border color should match variant text", () => {
      render(
        <NeonBadge variant="magenta" outline>
          Outline
        </NeonBadge>,
      );
      expect(screen.getByText("Outline").style.borderColor).toBe(
        BADGE_COLORS.magenta.text,
      );
    });
  });

  describe("When legacy shadcn variants are used", () => {
    it("Then default maps to cyan colors", () => {
      render(<NeonBadge variant="default">Default</NeonBadge>);
      expect(screen.getByText("Default")).toHaveStyle({
        color: BADGE_COLORS.cyan.text,
      });
    });

    it("Then secondary maps to teal colors", () => {
      render(<NeonBadge variant="secondary">Secondary</NeonBadge>);
      expect(screen.getByText("Secondary")).toHaveStyle({
        color: BADGE_COLORS.teal.text,
      });
    });

    it("Then destructive maps to red colors", () => {
      render(<NeonBadge variant="destructive">Destructive</NeonBadge>);
      expect(screen.getByText("Destructive")).toHaveStyle({
        color: BADGE_COLORS.red.text,
      });
    });
  });

  describe("When custom className is provided", () => {
    it("Then className should be merged", () => {
      render(<NeonBadge className="custom-badge">Tagged</NeonBadge>);
      expect(screen.getByText("Tagged")).toHaveClass("custom-badge");
    });
  });
});
