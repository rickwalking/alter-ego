/** Gherkin: tests/features/chat-polish.feature, chat-services-ae0676.feature */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import en from "@/i18n/locales/en.json";
import { PublicChatView } from "@/app/(public)/chat/public-chat-view";

type SendTarget =
  | string
  | ((signal: AbortSignal) => Promise<string>)
  | null
  | undefined;

const mocks = vi.hoisted(() => ({
  sendMessage:
    vi.fn<(content: string, target: SendTarget) => Promise<string>>(),
  createConversation: vi.fn<() => Promise<{ id: string }>>(),
  error: null as string | null,
}));

vi.mock("@/modules/conversation", () => ({
  CHAT_SEND_RESULT: { SENT: "sent", FAILED: "failed", IGNORED: "ignored" },
  CHAT_ERROR_KIND: {
    OFFLINE: "offline",
    TOO_LONG: "tooLong",
    LIMIT: "limit",
    NOT_FOUND: "notFound",
    SESSION_EXPIRED: "sessionExpired",
    GENERIC: "generic",
  },
  CHAT_MESSAGE_MAX_LENGTH: 2000,
  CHAT_LENGTH_COUNTER_RATIO: 0.8,
  useCreateConversation: () => ({ mutateAsync: mocks.createConversation }),
  useSseChat: () => ({
    messages: [],
    isStreaming: false,
    error: mocks.error,
    sendMessage: mocks.sendMessage,
    isBusy: () => false,
    startNewChat: vi.fn(),
  }),
}));

function composer(): HTMLTextAreaElement {
  return screen.getByPlaceholderText(/ask the alter-ego/i);
}

function typeAndSend(text: string): void {
  fireEvent.change(composer(), { target: { value: text } });
  fireEvent.keyDown(composer(), { key: "Enter" });
}

describe("PublicChatView", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.createConversation.mockResolvedValue({ id: "conv-1" });
    mocks.sendMessage.mockResolvedValue("sent");
    mocks.error = null;
  });

  /** Scenario: Public chat does not list conversation history */
  it("does not render conversation history sidebar", () => {
    render(<PublicChatView />);
    expect(
      screen.queryByRole("complementary", { name: /conversations/i }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByPlaceholderText(/search conversations/i),
    ).not.toBeInTheDocument();
  });

  it("shows sign-in hint for ephemeral sessions", () => {
    render(<PublicChatView />);
    expect(screen.getByText(/not saved after refresh/i)).toBeInTheDocument();
  });

  /** Scenario: The conversation and the message box share one readable column */
  it("lines the not-saved note up with the conversation column", () => {
    render(<PublicChatView />);
    expect(
      screen.getByText(/not saved after refresh/i).parentElement,
    ).toHaveClass("mx-auto", "w-full", "max-w-[calc(48rem+3rem)]", "px-6");
  });

  /** Scenario: The message shows as pending while the conversation is created */
  it("hands the hook a creator instead of waiting for the conversation", async () => {
    render(<PublicChatView />);
    typeAndSend("hello");

    await waitFor(() => expect(mocks.sendMessage).toHaveBeenCalledOnce());
    const [content, target] = mocks.sendMessage.mock.calls[0]!;
    expect(content).toBe("hello");
    expect(mocks.createConversation).not.toHaveBeenCalled();
    expect(typeof target).toBe("function");
    if (typeof target !== "function") return;
    await expect(target(new AbortController().signal)).resolves.toBe("conv-1");
    expect(mocks.createConversation).toHaveBeenCalledOnce();
  });

  /** Scenario: A failed send keeps the bubble and gives the text back */
  it("gives the typed text back when the send fails", async () => {
    mocks.sendMessage.mockResolvedValue("failed");
    render(<PublicChatView />);
    typeAndSend("offline message");

    await waitFor(() => expect(composer().value).toBe("offline message"));
  });

  it("clears the composer once the message is sent", async () => {
    render(<PublicChatView />);
    typeAndSend("hello");

    await waitFor(() => expect(mocks.sendMessage).toHaveBeenCalled());
    expect(composer().value).toBe("");
  });

  /** Scenario: The public chat has a main landmark and a skip link */
  it("puts the conversation in the main landmark", () => {
    render(<PublicChatView />);
    const main = screen.getByRole("main");
    expect(main).toHaveAttribute("id", "main-content");
    expect(main).toContainElement(composer());
  });

  // Scenario: The booking link is always visible
  it.each([null, "generic"])(
    "links to the booking page (error: %s)",
    (error) => {
      mocks.error = error;
      render(<PublicChatView />);
      expect(
        screen.getByRole("link", { name: en.booking.title }),
      ).toHaveAttribute("href", "/book");
    },
  );

  // Scenario: Ask about the services in one tap
  it("asks about the services in one tap", async () => {
    render(<PublicChatView />);
    const question = en.chat.empty.services;
    fireEvent.click(screen.getByRole("button", { name: question }));
    await waitFor(() => expect(mocks.sendMessage).toHaveBeenCalledOnce());
    expect(mocks.sendMessage.mock.calls[0]![0]).toBe(question);
  });
});
