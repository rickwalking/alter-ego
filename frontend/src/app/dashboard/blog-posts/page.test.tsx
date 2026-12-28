import { act } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import { deferred } from "@/test/deferred";
import en from "@/i18n/locales/en.json";
import BlogPostsPage from "./page";

/** Gherkin: tests/features/loading-signs-studio-ae0771.feature. */

const authenticatedFetch = vi.hoisted(() =>
  vi.fn<(...args: unknown[]) => Promise<Response>>(),
);
vi.mock("@/lib/authenticated-fetch", () => ({ authenticatedFetch }));
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

const TEXTS = en.dashboard.blogPosts;
const LOADING = en.studioLoading;

function list(title: string): Response {
  const post = {
    id: title,
    title,
    slug: title,
    status: "published",
    is_public: true,
    lock_version: 1,
    view_count: 0,
    comment_count: 0,
    created_at: "2026-07-01T00:00:00Z",
  };
  return Response.json({ items: [post], total: 1 });
}

function chooseStatus(value: string): void {
  fireEvent.change(screen.getByRole("combobox"), { target: { value } });
}

beforeEach(() => {
  authenticatedFetch.mockReset();
});

describe("the blog list", () => {
  // Scenario: The first load shows the shape of the content
  it("shows shapes, then the posts", async () => {
    const answer = deferred<Response>();
    authenticatedFetch.mockReturnValue(answer.promise);
    render(<BlogPostsPage />);
    expect(screen.getByRole("status")).toHaveTextContent(LOADING.posts);
    await act(async () => {
      answer.resolve(list("First"));
      await Promise.resolve();
    });
    expect(screen.getAllByText("First")[0]).toBeVisible();
    expect(screen.queryByText(LOADING.posts)).not.toBeInTheDocument();
  });

  // Scenario: A failed load is not a loading sign
  it("tells a failed load and shows no shapes", async () => {
    authenticatedFetch.mockResolvedValue(new Response(null, { status: 500 }));
    render(<BlogPostsPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      TEXTS.errors.loadFailed,
    );
    expect(screen.queryByText(LOADING.posts)).not.toBeInTheDocument();
  });

  // Scenario: A refresh keeps the content on the screen
  it("keeps the old posts, and only takes the newest answer", async () => {
    authenticatedFetch.mockResolvedValueOnce(list("Old"));
    render(<BlogPostsPage />);
    await screen.findAllByText("Old");
    const slow = deferred<Response>();
    const broken = deferred<Response>();
    const newest = deferred<Response>();
    authenticatedFetch
      .mockReturnValueOnce(slow.promise)
      .mockReturnValueOnce(broken.promise)
      .mockReturnValueOnce(newest.promise);
    chooseStatus("draft");
    chooseStatus("review");
    chooseStatus("published");
    expect(screen.getAllByText("Old")[0]).toBeVisible();
    expect(screen.getByText(LOADING.updating)).toBeVisible();
    await act(async () => {
      newest.resolve(list("Newest"));
      await Promise.resolve();
    });
    await act(async () => {
      slow.resolve(list("Slow"));
      await Promise.resolve();
    });
    await act(async () => {
      broken.reject(new Error("late"));
      await Promise.resolve();
    });
    expect(screen.getAllByText("Newest")[0]).toBeVisible();
    expect(screen.queryByText("Slow")).not.toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  // Scenario: A failed refresh keeps the content and says so
  it("keeps the old posts when a refresh fails", async () => {
    authenticatedFetch.mockResolvedValueOnce(list("Old"));
    render(<BlogPostsPage />);
    await screen.findAllByText("Old");
    authenticatedFetch.mockResolvedValue(new Response(null, { status: 500 }));
    chooseStatus("draft");
    expect(await screen.findByRole("alert")).toBeVisible();
    expect(screen.getAllByText("Old")[0]).toBeVisible();
  });
});
