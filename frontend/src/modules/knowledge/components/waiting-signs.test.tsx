import { beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen } from "@/test/utils";
import { deferred } from "@/test/deferred";
import en from "@/i18n/locales/en.json";
import type { Document } from "@/schemas/knowledge";
import { CarouselSourcesPanel } from "./carousel-sources-panel";
import { DocumentCard } from "./document-card";
import { DocumentForm } from "./document-form";
import { DocumentList } from "./document-list";

const apiCall = vi.hoisted(() => vi.fn());
vi.mock("@/lib/api-client", () => ({ apiCall, apiCallNoContent: vi.fn() }));

const T = en.knowledge;

function documentOf(id: string): Document {
  return {
    id,
    title: id,
    content: "text",
    status: "failed",
    scope: "personal",
    chunk_count: 1,
    metadata: {},
    created_at: "2026-10-01T10:00:00Z",
    updated_at: "2026-10-01T10:00:00Z",
  } as unknown as Document;
}

const deleteButton = (id: string): HTMLElement =>
  screen.getByRole("button", {
    name: T.document.delete.replace("{title}", id),
  });

describe("deleting a document", () => {
  const list = {
    documents: [documentOf("a"), documentOf("b")],
    onCreateNew: vi.fn(),
    onUploadNew: vi.fn(),
    onDeleteDocument: vi.fn(),
  };

  // Scenario: Only the pressed button looks busy
  it("marks the document that goes, and closes the others", () => {
    render(<DocumentList {...list} deletingId="a" />);
    expect(deleteButton("a")).toHaveAttribute("aria-busy", "true");
    expect(deleteButton("b")).toHaveAttribute("aria-busy", "false");
    expect(deleteButton("b")).toBeDisabled();
  });

  // Scenario: An error brings the button back
  it("says that it did not work, and can be pressed again", () => {
    render(<DocumentList {...list} deleteFailed />);
    expect(screen.getByRole("alert")).toHaveTextContent(
      T.document.deleteFailed,
    );
    expect(deleteButton("a")).toBeEnabled();
  });
});

// Scenario: A button shows its work at once
describe("the other buttons", () => {
  it("shows the retry and the change of scope at work", () => {
    render(
      <DocumentCard
        document={documentOf("a")}
        onRetry={vi.fn()}
        retrying
        onChangeScope={vi.fn()}
        changingScope
      />,
    );
    for (const name of [T.document.retrying, T.scope.changing]) {
      expect(screen.getByRole("button", { name })).toHaveAttribute(
        "aria-busy",
        "true",
      );
    }
  });

  it("closes the form of a new document while it is saved", () => {
    const { rerender } = render(
      <DocumentForm onSubmit={vi.fn()} onCancel={vi.fn()} saving />,
    );
    expect(screen.getByRole("button", { name: T.form.submit })).toBeDisabled();
    expect(screen.getByRole("button", { name: T.form.cancel })).toBeDisabled();
    rerender(<DocumentForm onSubmit={vi.fn()} onCancel={vi.fn()} saveFailed />);
    expect(screen.getByRole("alert")).toHaveTextContent(T.form.saveFailed);
    expect(screen.getByRole("button", { name: T.form.submit })).toBeEnabled();
  });
});

describe("the sources of the carousels", () => {
  beforeEach(() => {
    apiCall.mockReset();
  });

  // Scenario: The first load shows the shape of the content
  // Scenario: A refresh keeps the content on the screen
  it("shows shapes first, and keeps the page while the next one loads", async () => {
    const pending = deferred<unknown>();
    apiCall.mockReturnValue(pending.promise);
    render(<CarouselSourcesPanel />);
    expect(screen.getByRole("status")).toHaveTextContent(
      en.studioLoading.sources,
    );
    act(() =>
      pending.resolve({
        items: [
          {
            id: "s1",
            title: "The first source",
            source_type: "note",
            url: null,
            project_id: "p1",
            project_title: "A carousel",
            created_at: "2026-10-01T10:00:00Z",
          },
        ],
        total: 40,
        limit: 20,
        offset: 0,
        carousels: [],
      }),
    );
    await screen.findByText("The first source");
    apiCall.mockReturnValue(new Promise(() => undefined));
    const next = screen.getByRole("button", { name: T.carouselSources.next });
    fireEvent.click(next);
    expect(await screen.findByRole("status")).toHaveTextContent(
      en.studioLoading.updating,
    );
    expect(screen.getByText("The first source")).toBeVisible();
    expect(next).toBeDisabled();
  });
});
