/** Gherkin: tests/features/review-publish-page-ae0749.feature */
import { afterEach, describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor, within } from "@/test/utils";
import {
  approvedState,
  PUBLISH_ROUTE,
  routes,
  showPage,
  STATUS_ROUTE,
  type PageSetup,
  type ShownPage,
} from "./review-page.test-utils";

vi.unmock("next-intl");
const push = vi.hoisted(() => vi.fn());
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

afterEach(() => {
  vi.unstubAllGlobals();
  push.mockClear();
});

const REPAIR = "POST /api/carousels/p1/repair";
const REPUBLISH = "POST /api/carousels/p1/republish";
const UNPUBLISH = "POST /api/carousels/p1/unpublish";

function approved(setup: PageSetup = {}): ShownPage {
  return showPage({ state: approvedState(), ...setup });
}

function channel(name: string) {
  return within(screen.getByRole("region", { name }));
}

function status(body: Record<string, unknown>): PageSetup {
  return { answers: { [STATUS_ROUTE]: { body } } };
}

describe("where an approved carousel goes", () => {
  // Scenario: The channels show after the approval
  it("offers every channel of the personal studio", () => {
    approved();
    expect(screen.getByText("Choose where to publish")).toBeVisible();
    for (const name of ["Instagram", "LinkedIn", "Site and blog", "Files"]) {
      expect(screen.getByRole("region", { name })).toBeVisible();
    }
  });

  // Scenario: LinkedIn is posted by hand
  it("lists the steps for LinkedIn", () => {
    approved();
    const steps = channel("LinkedIn").getAllByRole("listitem");
    expect(steps.map((step) => step.textContent)).toEqual([
      "Copy the text (PT)",
      "Download the PDF (PT)",
      "Open LinkedIn Paste the text and attach the PDF as a document.",
    ]);
  });

  // Scenario: Publication is off
  it("puts the files first for a company that may not publish", async () => {
    approved({ company: { publishes: false } });
    expect(await screen.findByText("The files are ready")).toBeVisible();
    const headings = screen
      .getAllByRole("heading", { level: 3 })
      .map((each) => each.textContent);
    expect(headings).toEqual(["Files", "Publish"]);
    expect(screen.getByText(/Publishing is off/)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Publish now" })).toBeNull();
  });

  // Scenario: A company that may publish
  it("gives a company Instagram and the site, without LinkedIn or blog", async () => {
    approved({ company: { publishes: true } });
    expect(
      await screen.findByRole("button", { name: "Publish now" }),
    ).toBeEnabled();
    expect(screen.getByRole("region", { name: "Site" })).toBeVisible();
    expect(screen.queryByRole("region", { name: "LinkedIn" })).toBeNull();
    expect(
      screen.queryByRole("button", { name: "Write blog post" }),
    ).toBeNull();
    expect(screen.getAllByRole("tab").map((tab) => tab.textContent)).toEqual([
      "Caption",
    ]);
  });
});

describe("Instagram", () => {
  // Scenario: The caption is published on Instagram
  it("sends the saved caption and says how it went", async () => {
    const { sent } = approved({
      answers: { [PUBLISH_ROUTE]: { body: { status: "queued" } } },
    });
    fireEvent.click(screen.getByRole("button", { name: "Publish now" }));
    expect(await screen.findByText("Queued for publishing.")).toBeVisible();
    expect(sent).toContainEqual({
      route: PUBLISH_ROUTE,
      body: { caption: "Uma legenda #ia" },
    });
    expect(screen.queryByRole("button", { name: "Publish now" })).toBeNull();
  });

  // Scenario: An Instagram post that failed can be tried again
  it("says why a post failed and offers another try", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    approved({
      answers: {
        [PUBLISH_ROUTE]: {
          body: { status: "failed", error_message: "100" },
        },
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "Publish now" }));
    expect(
      await screen.findByText(/^Publishing on Instagram failed\. .*: 100$/),
    ).toBeVisible();
    expect(screen.getByRole("button", { name: "Try again" })).toBeEnabled();
  });

  // Scenario: The server refuses to publish
  it("says a refusal in plain words", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    approved({ answers: { [PUBLISH_ROUTE]: { status: 503, body: {} } } });
    fireEvent.click(screen.getByRole("button", { name: "Publish now" }));
    expect(
      await screen.findByText("Publishing on Instagram failed."),
    ).toBeVisible();
    expect(screen.queryByText(/HTTP/)).toBeNull();
    expect(screen.getByRole("button", { name: "Try again" })).toBeEnabled();
  });

  // Scenario: The server says why it does not publish
  it.each([
    ["autopilot_run_not_publishing", /autopilot is still working/],
    ["instagram_publish_in_progress", /already being published/],
    ["final_review_approve_refused", /final review could not be approved/],
    ["workflow_not_approved_for_publish", /not approved yet/],
    ["carousel_not_completed", /files of this carousel are not ready/],
    ["caption_not_saved", /differs from the saved one/],
    ["caption_missing", /caption is empty/],
    ["carousel_avatar_missing", /profile photo of this carousel is missing/],
  ])("says why the server refused with %s", async (detail, reason) => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    approved({
      answers: { [PUBLISH_ROUTE]: { status: 409, body: { detail } } },
    });
    fireEvent.click(screen.getByRole("button", { name: "Publish now" }));
    expect(await screen.findByText(reason)).toBeVisible();
  });

  // Scenario: An Instagram post that failed can be tried again
  it("knows a post that failed before the page was opened", async () => {
    approved(status({ state: "failed", error: "timeout" }));
    expect(
      await screen.findByText("The last try to publish on Instagram failed."),
    ).toBeVisible();
    expect(screen.getByRole("button", { name: "Try again" })).toBeEnabled();
  });

  it("does not take a failed autopilot run for a failed post", async () => {
    const { sent } = approved(status({ state: "failed" }));
    await waitFor(() => expect(routes(sent, "GET")).toContain(STATUS_ROUTE));
    expect(screen.getByRole("button", { name: "Publish now" })).toBeEnabled();
    expect(screen.queryByText(/last try/)).toBeNull();
  });

  // Scenario: An Instagram post that is out links to it
  it("links to a post that is out and does not publish it twice", async () => {
    const permalink = "https://www.instagram.com/p/abc/";
    approved(status({ state: "published", permalink }));
    expect(await screen.findByText("Published on Instagram")).toBeVisible();
    expect(screen.getByRole("link", { name: "See post" })).toHaveAttribute(
      "href",
      permalink,
    );
    expect(screen.queryByRole("button", { name: "Publish now" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Schedule" })).toBeNull();
  });

  it("waits for a post that is on its way", async () => {
    approved(status({ state: "publishing" }));
    expect(await screen.findByText("Publishing on Instagram…")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Publish now" })).toBeNull();
  });

  // Scenario: The Instagram post is scheduled, moved and cancelled
  it("schedules, moves and cancels a post", async () => {
    const at = "2026-12-30T21:00:00Z";
    let scheduled: string | null = null;
    const route = "/api/carousels/p1/publish/instagram/schedule";
    const { sent } = approved({
      answers: {
        [STATUS_ROUTE]: () => ({
          body: { state: "none", scheduled_at: scheduled },
        }),
        "GET /api/carousels/p1/publish/instagram/slots": {
          body: {
            days: [
              {
                day: "2026-12-30",
                label: "Wed 30/12",
                starred: true,
                times: [{ at, time: "18:00", reason: "best" }],
              },
            ],
          },
        },
        [`PUT ${route}`]: () => {
          scheduled = at;
          return { body: { scheduled_at: at } };
        },
        [`DELETE ${route}`]: () => {
          scheduled = null;
          return { status: 204 };
        },
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "Schedule" }));
    fireEvent.click(await screen.findByRole("button", { name: /18:00/ }));
    expect(await screen.findByText(/^Scheduled for .*Brasília/)).toBeVisible();
    expect(screen.getByRole("button", { name: "Change time" })).toBeEnabled();

    fireEvent.click(screen.getByRole("button", { name: /^Cancel/ }));
    expect(
      await screen.findByRole("button", { name: "Schedule" }),
    ).toBeEnabled();
    expect(routes(sent, "PUT")).toEqual([`PUT ${route}`]);
    expect(routes(sent, "DELETE")).toEqual([`DELETE ${route}`]);
  });

  // Scenario: A text over the limit cannot be published
  it("does not publish a caption over the limit", () => {
    approved({ project: { caption: "a".repeat(2201) } });
    expect(screen.getByText("2,201 of 2,200 characters")).toHaveClass(
      "text-neon-red",
    );
    expect(screen.getByRole("button", { name: "Publish now" })).toBeDisabled();
    expect(screen.getByText(/over Instagram's limit/)).toBeVisible();
  });
});

describe("the site", () => {
  // Scenario: After a site publish the link opens the published blog post
  it("links to the blog post made from the carousel", async () => {
    const post = {
      id: "b1",
      slug: "agentes",
      title: "Agentes",
      keywords: [],
      origin: "ai",
    };
    approved({
      project: { is_public: true },
      answers: {
        "GET /api/public/blog-posts": {
          body: { items: [post], total: 1, limit: 1, offset: 0 },
        },
      },
    });
    await waitFor(() =>
      expect(screen.getByRole("link", { name: "See page" })).toHaveAttribute(
        "href",
        "/blog/b1",
      ),
    );
  });

  // Scenario: After a site publish without a blog post the link opens the public carousel
  // Scenario: The carousel is published on the site
  it("publishes the carousel and links to its page", async () => {
    approved({
      answers: { "POST /api/carousels/p1/publish": { status: 204 } },
      reread: { is_public: true },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Publish on the site" }),
    );
    expect(
      await screen.findByText("The carousel is on the site"),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "See page" })).toHaveAttribute(
      "href",
      "/carousels/p1",
    );
  });

  // Scenario: A failed site publish shows no link
  it("says when publishing on the site failed", async () => {
    approved({
      answers: { "POST /api/carousels/p1/publish": { status: 500 } },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Publish on the site" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Could not publish on the site.",
    );
    expect(screen.queryByRole("link", { name: "See page" })).toBeNull();
  });

  // Scenario: The carousel is taken off the site
  it("asks first, says what stays, and takes it off", async () => {
    const { sent } = approved({
      project: { is_public: true },
      answers: { [UNPUBLISH]: { status: 204 } },
      reread: { is_public: false },
    });
    fireEvent.click(screen.getByRole("button", { name: "Take off the site" }));
    const dialog = within(screen.getByRole("dialog"));
    expect(dialog.getByText(/blog post made from it stays/)).toBeVisible();
    expect(dialog.getByText(/direct address of a picture/)).toBeVisible();
    expect(routes(sent)).toEqual([]);

    fireEvent.click(dialog.getByRole("button", { name: "Take off the site" }));
    expect(
      await screen.findByRole("button", { name: "Publish on the site" }),
    ).toBeVisible();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(routes(sent)).toEqual([UNPUBLISH]);
  });

  // Scenario: Taking the carousel off the site fails
  it("keeps the question open when it is refused", async () => {
    approved({
      project: { is_public: true },
      answers: { [UNPUBLISH]: { status: 409, body: { detail: "busy" } } },
    });
    fireEvent.click(screen.getByRole("button", { name: "Take off the site" }));
    const dialog = within(screen.getByRole("dialog"));
    fireEvent.click(dialog.getByRole("button", { name: "Take off the site" }));
    expect(await dialog.findByRole("alert")).toHaveTextContent(/\w/);
    expect(screen.getByText("The carousel is on the site")).toBeInTheDocument();
  });
});

describe("the blog post", () => {
  const FROM_CAROUSEL = "POST /api/blog-posts/from-carousel";

  function write(answer: { status: number; body?: unknown }): void {
    approved({ answers: { [FROM_CAROUSEL]: answer } });
    fireEvent.click(screen.getByRole("button", { name: "Write blog post" }));
  }

  it("opens the draft that is being written", async () => {
    write({ status: 202, body: { id: "b1", generation: { attempt: 1 } } });
    await waitFor(() =>
      expect(push).toHaveBeenCalledWith(expect.stringContaining("b1")),
    );
  });

  it("leads to the post there is already", async () => {
    write({
      status: 409,
      body: { code: "blog_post_exists_for_project", post_id: "b2" },
    });
    expect(
      await screen.findByRole("link", { name: "Open the post" }),
    ).toHaveAttribute("href", expect.stringContaining("b2"));
  });

  it("says when the post could not be created", async () => {
    write({ status: 500 });
    expect(await screen.findByText(/Could not create the post/)).toBeVisible();
  });
});

describe("the files", () => {
  const REPAIRED = {
    body: {
      project_id: "p1",
      status: "noop",
      repaired: [],
      validation: {
        validation_status: "valid",
        validated_at: "2026-12-27T00:00:00Z",
        blocking: false,
        violations: [],
      },
      needs_republish: false,
    },
  };

  function makeAgain(answers: PageSetup["answers"]): ShownPage {
    const shown = approved({ answers });
    fireEvent.click(screen.getByRole("button", { name: "Make files again" }));
    return shown;
  }

  // Scenario: The files are made again
  it("checks the texts, makes the files and shows the new ones", async () => {
    const { sent } = makeAgain({
      [REPAIR]: REPAIRED,
      [REPUBLISH]: {
        body: { project_id: "p1", status: "ok", artifact_version: "v9" },
      },
    });
    expect(await screen.findByText(/^Files made again/)).toBeVisible();
    expect(routes(sent)).toEqual([REPAIR, REPUBLISH]);
    expect(
      screen.getByRole<HTMLImageElement>("img", { name: /, slide 1/ }).src,
    ).toContain("v9");
  });

  // Scenario: The files wait for a running step
  it("says to wait and makes nothing while a step runs", async () => {
    const { sent } = makeAgain({ [REPAIR]: { status: 409 } });
    expect(await screen.findByText(/A step of this carousel/)).toBeVisible();
    expect(routes(sent)).toEqual([REPAIR]);
  });

  it("waits for a correction that takes longer", async () => {
    const queued = { body: { ...REPAIRED.body, status: "queued" } };
    const { sent } = makeAgain({ [REPAIR]: queued });
    expect(await screen.findByText(/being corrected/)).toBeVisible();
    expect(routes(sent)).toEqual([REPAIR]);
  });

  it("makes them even if the texts could not be checked, and says when it fails", async () => {
    makeAgain({ [REPAIR]: { status: 500 }, [REPUBLISH]: { status: 500 } });
    expect(await screen.findByText(/Could not make the files/)).toBeVisible();
  });
});
