import { describe, expect, it, vi } from "vitest";

vi.mock("react/compiler-runtime", () => ({
  c: (size: number) =>
    Array.from({ length: size }, () => Symbol.for("react.memo_cache_sentinel")),
}));
const guard = vi.hoisted(() => vi.fn(() => Promise.resolve()));
vi.mock("@/lib/owner-resource", () => ({ notFoundUnlessOwnerResource: guard }));
const otherStudio = vi.hoisted(() =>
  vi.fn<() => Promise<{ company: string | null } | null>>(() =>
    Promise.resolve(null),
  ),
);
vi.mock("@/lib/carousel-company", () => ({ otherStudioOf: otherStudio }));
vi.mock("@/i18n/request-locale", () => ({
  getRequestLocale: () => Promise.resolve("pt"),
}));

import CreateProjectLayout from "./layout";
import BlogPostLayout from "@/app/dashboard/blog-posts/[id]/layout";

const ID = "0f8fad5b-d9cb-469f-a165-70867728950e";

describe("dashboard id layouts", () => {
  // Scenario: An unknown carousel workspace answers 404
  it("checks the carousel before rendering the workspace", async () => {
    const child = <p>workspace</p>;
    const result = await CreateProjectLayout({
      children: child,
      params: Promise.resolve({ id: ID }),
    });
    expect(result).toBe(child);
    const [id, path] = guard.mock.calls[0] as unknown as [
      string,
      (id: string) => string,
    ];
    expect(id).toBe(ID);
    expect(path(ID)).toBe(`/api/carousels/${ID}`);
  });

  // Scenario: An unknown blog post editor answers 404
  it("checks the blog post before rendering the editor", async () => {
    const child = <p>editor</p>;
    const result = await BlogPostLayout({
      children: child,
      params: Promise.resolve({ id: ID }),
    });
    expect(result).toBe(child);
    const [, path] = guard.mock.calls.at(-1) as unknown as [
      string,
      (id: string) => string,
    ];
    expect(path(ID)).toBe(`/api/blog-posts/${ID}`);
  });
});

describe("a carousel of another company", () => {
  // Scenario: A carousel of another company
  it("renders the workspace with that company's wording and rules", async () => {
    otherStudio.mockResolvedValueOnce({ company: "seguros-teste" });
    const result = (await CreateProjectLayout({
      children: <p>workspace</p>,
      params: Promise.resolve({ id: ID }),
    })) as React.ReactElement<{
      messages: { common: { appName: string } };
      children: React.ReactElement;
    }>;
    expect(result.props.messages.common.appName).toBe("Estúdio");
    expect(result.props.children.props).toMatchObject({
      personal: false,
      company: "seguros-teste",
    });
  });
});
