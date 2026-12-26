import { describe, expect, it, vi } from "vitest";

vi.mock("next-intl/server", () => ({
  getTranslations: vi.fn((namespace: string) =>
    Promise.resolve((key: string) => `${namespace}.${key}`),
  ),
}));

import { generateMetadata } from "./page";

describe("Public carousels page metadata (AE-0444)", () => {
  it("has its own metadata", async () => {
    const metadata = await generateMetadata();

    expect(metadata).toMatchObject({
      title: "pageTitles.carousels · pageTitles.suffix",
      description: "carousels.metaDescription",
      openGraph: {
        title: "pageTitles.carousels · pageTitles.suffix",
        description: "carousels.metaDescription",
        type: "website",
      },
    });
  });
});
