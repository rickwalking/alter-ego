/** Gherkin: tests/features/linkedin-direct-ae0753.feature */
import { afterEach, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@/test/utils";
import { LinkedInBlock } from "./linkedin-block";

vi.unmock("next-intl");
afterEach(() => vi.unstubAllGlobals());

// Scenario: The carousel is not approved
it("offers only the steps by hand before the approval", async () => {
  const fetched = vi.fn(() =>
    Promise.resolve(
      Response.json({
        offered: true,
        connection: null,
        post: {
          state: "none",
          scheduled_at: null,
          address: null,
          problem: null,
        },
      }),
    ),
  );
  vi.stubGlobal("fetch", fetched);
  render(
    <LinkedInBlock
      projectId="p1"
      mayPublish={false}
      text="Texto"
      language="pt"
      pdfHref="/pdf"
      unsaved={false}
    />,
  );
  await waitFor(() => expect(fetched).toHaveBeenCalled());
  expect(screen.getAllByRole("listitem")).toHaveLength(3);
  expect(screen.queryByRole("button", { name: /Connect/ })).toBeNull();
});
