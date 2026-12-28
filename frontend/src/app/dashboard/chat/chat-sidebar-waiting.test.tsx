import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@/test/utils";
import en from "@/i18n/locales/en.json";
import { ChatSidebar } from "./chat-sidebar";

const T = en.chat.sidebar;
const BASE = {
  conversations: [],
  activeConv: "",
  onSelectConversation: vi.fn(),
};

describe("the conversations of the chat", () => {
  // Scenario: The first load shows the shape of the content
  it("shows shapes, and not that nothing matches, while they load", () => {
    render(<ChatSidebar {...BASE} loading query="plan" />);
    expect(screen.getByRole("status")).toHaveTextContent(
      en.studioLoading.conversations,
    );
    expect(screen.queryByText(T.noMatches)).not.toBeInTheDocument();
  });

  // Scenario: A button shows its work at once
  it("shows that more conversations are on their way", () => {
    const more = { hasMore: true, onLoadMore: vi.fn() };
    const { rerender } = render(<ChatSidebar {...BASE} {...more} />);
    const button = screen.getByRole("button", { name: T.showMore });
    expect(button).toBeEnabled();
    rerender(<ChatSidebar {...BASE} {...more} loadingMore />);
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
  });
});
