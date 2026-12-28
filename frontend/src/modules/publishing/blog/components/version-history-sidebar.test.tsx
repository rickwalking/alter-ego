import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { v2Document } from "../editor.test-utils";
import { snapshotText, VersionHistorySidebar } from "./version-history-sidebar";

/** Gherkin: tests/features/blog_editor_ae0424.feature (version snapshots, restore) and tests/features/blog_editor_errors_ae0438.feature (a failed restore shows its error). */

describe("VersionHistorySidebar", () => {
  // Scenario: The versions cannot be read (loading-signs-studio-ae0771)
  it("does not call a failed load an empty list", () => {
    const onRetryLoad = vi.fn();
    render(
      <VersionHistorySidebar
        versions={[]}
        loading={false}
        loadFailed
        onRetryLoad={onRetryLoad}
        currentText=""
        disabled={false}
        onRestore={vi.fn()}
      />,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The versions could not be loaded.",
    );
    expect(screen.queryByText("No saved versions yet.")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetryLoad).toHaveBeenCalledOnce();
  });

  it("lists versions, previews the snapshot and restores", () => {
    const onRestore = vi.fn();
    render(
      <VersionHistorySidebar
        versions={[
          { version_number: 1, title: "T1", snapshot: v2Document() },
          { version_number: 2 },
        ]}
        loading={false}
        loadFailed={false}
        onRetryLoad={vi.fn()}
        currentText="Agora"
        disabled={false}
        onRestore={onRestore}
      />,
    );
    expect(screen.getByText("T1")).toBeInTheDocument();
    const labels = screen
      .getAllByText(/^Version \d$/)
      .map((el) => el.textContent);
    expect(labels).toEqual(["Version 2", "Version 1"]);
    fireEvent.click(screen.getByText("Version 1"));
    expect(screen.getByText(/Corpo um/)).toBeInTheDocument();
    expect(screen.getByText("Agora")).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: "Restore this version" }),
    );
    expect(onRestore).toHaveBeenCalledWith(1);
  });

  it("shows the restore error inside the sidebar", async () => {
    const onRestore = vi.fn().mockResolvedValue({
      kind: "validation",
      detail: "blog_version_empty",
    });
    render(
      <VersionHistorySidebar
        versions={[{ version_number: 1, snapshot: v2Document() }]}
        loading={false}
        loadFailed={false}
        onRetryLoad={vi.fn()}
        currentText="Agora"
        disabled={false}
        onRestore={onRestore}
      />,
    );
    fireEvent.click(screen.getByText("Version 1"));
    fireEvent.click(
      screen.getByRole("button", { name: "Restore this version" }),
    );
    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "This version has no content",
      ),
    );
  });

  it("shows the loading and empty states", () => {
    const { rerender } = render(
      <VersionHistorySidebar
        versions={[]}
        loading
        loadFailed={false}
        onRetryLoad={vi.fn()}
        currentText=""
        disabled
        onRestore={vi.fn()}
      />,
    );
    expect(screen.getByText("Loading the versions…")).toBeInTheDocument();
    rerender(
      <VersionHistorySidebar
        versions={[]}
        loading={false}
        loadFailed={false}
        onRetryLoad={vi.fn()}
        currentText=""
        disabled
        onRestore={vi.fn()}
      />,
    );
    expect(screen.getByText("No saved versions yet.")).toBeInTheDocument();
  });

  it("clips long previews and reads only v2 snapshots", () => {
    expect(snapshotText({ markdown: "x" })).toBe("");
    expect(snapshotText(undefined)).toBe("");
    expect(snapshotText(v2Document())).toBe(
      "Um\n\nCorpo um\n\nDois\n\nCorpo dois\n\nCorpo três",
    );
    render(
      <VersionHistorySidebar
        versions={[{ version_number: 3, snapshot: v2Document() }]}
        loading={false}
        loadFailed={false}
        onRetryLoad={vi.fn()}
        currentText={"y".repeat(500)}
        disabled={false}
        onRestore={vi.fn()}
      />,
    );
    fireEvent.click(screen.getByText("Version 3"));
    expect(screen.getByText(`${"y".repeat(400)}…`)).toBeInTheDocument();
  });
});
