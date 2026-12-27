import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { NotificationCenter } from "@/modules/editorial/workflow/components/notification-center";
import type { NotificationItem } from "@/modules/editorial/workflow/types";

vi.mock("next-intl", () => ({
  useLocale: () => "pt",
  useTranslations: () => (key: string) => key,
}));

const NOTIFICATION: NotificationItem = {
  id: "n-1",
  user_id: "u-1",
  notification_type: "review_requested",
  title: "Revisão pendente",
  body: null,
  status: "unread",
  content_id: null,
  content_type: null,
  deadline_at: null,
  created_at: new Date(2026, 9, 17, 14, 5).toISOString(),
};

const hookState: { error: string | null; notifications: NotificationItem[] } = {
  error: null,
  notifications: [NOTIFICATION],
};

vi.mock("@/modules/editorial/workflow/hooks/use-notifications", () => ({
  useNotifications: () => ({
    notifications: hookState.notifications,
    unreadCount: 1,
    loading: false,
    error: hookState.error,
    markRead: vi.fn(),
  }),
}));

describe("NotificationCenter (AE-0417)", () => {
  // Scenario: Workflow notifications show their time in the active locale
  it("shows the notification time in the active locale", () => {
    render(<NotificationCenter />);
    fireEvent.click(screen.getByRole("button", { name: "ariaLabel" }));
    expect(screen.getByText("Revisão pendente")).toBeInTheDocument();
    expect(screen.getByText("17/10/2026, 14:05")).toBeInTheDocument();
  });

  // Scenario: A failed "mark as read" is shown in the notification panel
  it("shows the notifications error in the panel", () => {
    hookState.error = "markReadFailed";
    render(<NotificationCenter />);
    fireEvent.click(screen.getByRole("button", { name: "ariaLabel" }));
    expect(screen.getByRole("alert")).toHaveTextContent("markReadFailed");
    hookState.error = null;
  });

  // Scenario: A scheduled post failed while nobody looked
  it("says a LinkedIn notice in the language of the page", () => {
    hookState.notifications = [
      {
        ...NOTIFICATION,
        notification_type: "linkedin_not_posted",
        title: "LinkedIn post failed",
        body: "sent text",
      },
    ];
    render(<NotificationCenter />);
    fireEvent.click(screen.getByRole("button", { name: "ariaLabel" }));
    expect(screen.getByText("linkedinTitle")).toBeInTheDocument();
    expect(screen.getByText("linkedinBody")).toBeInTheDocument();
    expect(screen.queryByText("sent text")).toBeNull();
    hookState.notifications = [NOTIFICATION];
  });
});
