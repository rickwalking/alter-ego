import { existsSync } from "node:fs";
import { join } from "node:path";
import type { ComponentType } from "react";
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@/test/utils";
import en from "@/i18n/locales/en.json";
import UsersLoading from "@/app/(admin)/admin/users/loading";
import AnalyticsLoading from "./analytics/loading";
import BlogPostEditLoading from "./blog-posts/[id]/edit/loading";
import { BlogPostsSkeleton } from "./blog-posts/blog-posts-skeleton";
import CalendarLoading from "./calendar/loading";
import ChatLoading from "./chat/loading";
import {
  WorkspaceBodySkeleton,
  WorkspacePageSkeleton,
} from "./create/[id]/workspace-skeleton";
import { CompanyCreateSkeleton } from "./create/company/company-create-skeleton";
import KnowledgeLoading from "./knowledge/loading";
import PalettesLoading from "./palettes/loading";
import PersonasLoading from "./personas/loading";
import QueueLoading from "./queue/loading";
import RubricsLoading from "./rubrics/loading";
import WorkflowLoading from "./workflow/loading";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
}));

const TEXTS = en.studioLoading;
const SHAPES = ".animate-pulse";
const DASHBOARD = join(process.cwd(), "src/app/dashboard");

const SCREENS: readonly [string, ComponentType, string][] = [
  ["analytics", AnalyticsLoading, TEXTS.analytics],
  ["blog editor", BlogPostEditLoading, TEXTS.post],
  ["blog list", BlogPostsSkeleton, TEXTS.posts],
  ["board", WorkflowLoading, TEXTS.board],
  ["calendar", CalendarLoading, TEXTS.calendar],
  ["chat", ChatLoading, TEXTS.conversations],
  ["company form", CompanyCreateSkeleton, TEXTS.createForm],
  ["knowledge", KnowledgeLoading, TEXTS.documents],
  ["palettes", PalettesLoading, TEXTS.palettes],
  ["personas", PersonasLoading, TEXTS.personas],
  ["queue", QueueLoading, TEXTS.queue],
  ["rubrics", RubricsLoading, TEXTS.rubrics],
  ["users", UsersLoading, TEXTS.users],
  ["workspace", WorkspacePageSkeleton, TEXTS.workspace],
  ["workspace step", WorkspaceBodySkeleton, TEXTS.workspace],
];

describe("the studio screens while they load", () => {
  // Scenario: The first load shows the shape of the content
  // Scenario: Screen readers hear one sentence
  it.each(SCREENS)("%s: grey shapes and one sentence", (_, Screen, text) => {
    const { container } = render(<Screen />);
    expect(container.querySelectorAll(SHAPES).length).toBeGreaterThan(3);
    expect(screen.getByRole("status")).toHaveTextContent(text);
    container.querySelectorAll(SHAPES).forEach((shape) => {
      expect(shape.closest('[aria-hidden="true"]')).not.toBeNull();
    });
  });

  // Scenario: An unknown carousel or post still answers 404
  it.each(["", "create", "create/[id]", "blog-posts", "blog-posts/[id]"])(
    "no loading page wraps the server check at '%s'",
    (folder) => {
      expect(existsSync(join(DASHBOARD, folder, "loading.tsx"))).toBe(false);
    },
  );
});
