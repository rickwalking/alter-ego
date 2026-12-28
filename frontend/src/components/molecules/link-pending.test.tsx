import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@/test/utils";
import en from "@/i18n/locales/en.json";
import { LinkPending } from "./link-pending";

const linkStatus = vi.hoisted(() => ({ pending: false }));
vi.mock("next/link", () => ({ useLinkStatus: () => linkStatus }));

// Scenario: A button shows its work at once
describe("LinkPending", () => {
  beforeEach(() => {
    linkStatus.pending = false;
  });

  it("shows nothing before the link is used", () => {
    render(<LinkPending />);
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("says that the page is opening", () => {
    linkStatus.pending = true;
    render(<LinkPending className="ml-2" />);
    expect(screen.getByRole("status")).toHaveTextContent(
      en.studioLoading.opening,
    );
    expect(screen.getByRole("status")).toHaveClass("ml-2");
  });
});
