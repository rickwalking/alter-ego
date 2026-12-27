/** Gherkin: tests/features/linkedin-direct-ae0753.feature */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor, within } from "@/test/utils";
import {
  approvedState,
  LINKEDIN_ROUTE,
  routes,
  showPage,
  type PageSetup,
  type ShownPage,
} from "./review-page.test-utils";

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const POST = "POST /api/carousels/p1/publish/linkedin";
const CANCEL = "DELETE /api/carousels/p1/publish/linkedin";
const START = "POST /api/carousels/linkedin/connection/start";
const DISCONNECT = "DELETE /api/carousels/linkedin/connection";
const PROFILE = {
  name: "Ana Prado",
  ends_at: "2027-02-20T12:00:00Z",
  ended: false,
  ends_soon: false,
};
const POST_NONE = {
  state: "none",
  scheduled_at: null,
  address: null,
  problem: null,
};
const LATER = "2099-01-05T12:00:00Z";
const assign = vi.fn();

function standing(
  post: Record<string, unknown> = {},
  connection: Record<string, unknown> | null = PROFILE,
): { body: unknown } {
  return {
    body: { offered: true, connection, post: { ...POST_NONE, ...post } },
  };
}

function open(
  answer: { body: unknown },
  answers: PageSetup["answers"] = {},
  setup: PageSetup = {},
): ShownPage {
  return showPage({
    state: approvedState(),
    ...setup,
    answers: { [LINKEDIN_ROUTE]: answer, ...answers },
  });
}

function block() {
  return within(screen.getByRole("region", { name: "LinkedIn" }));
}

function press(name: string): void {
  fireEvent.click(block().getByRole("button", { name }));
}

beforeEach(() => {
  vi.spyOn(console, "error").mockImplementation(() => undefined);
  vi.stubGlobal("location", {
    href: window.location.href,
    origin: window.location.origin,
    pathname: "/dashboard/create/p1",
    search: "?step=review",
    assign,
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
  assign.mockClear();
});

describe("before a profile is connected", () => {
  // Scenario: LinkedIn is not set up
  it("shows only the steps by hand without the app", async () => {
    const { sent } = showPage({ state: approvedState() });
    await waitFor(() =>
      expect(sent.map((each) => each.route)).toContain(LINKEDIN_ROUTE),
    );
    expect(block().getAllByRole("listitem")).toHaveLength(3);
    expect(block().queryByRole("button", { name: /Connect/ })).toBeNull();
  });

  // Scenario: No profile is connected
  it("leads to LinkedIn and remembers the page", async () => {
    open(standing({}, null), {
      [START]: { body: { address: "https://www.linkedin.com/oauth?x=1" } },
    });
    await screen.findByRole("button", { name: "Connect LinkedIn" });
    expect(block().getByText("Post by hand")).toBeVisible();
    expect(block().queryByRole("button", { name: /^Publish/ })).toBeNull();
    press("Connect LinkedIn");
    await waitFor(() =>
      expect(assign).toHaveBeenCalledWith("https://www.linkedin.com/oauth?x=1"),
    );
    expect(window.sessionStorage.getItem("linkedin-return")).toBe(
      "/dashboard/create/p1?step=review",
    );
  });

  // Scenario: LinkedIn's address is another site
  it("goes to no other site", async () => {
    open(standing({}, null), {
      [START]: { body: { address: "https://www.linkedin.com.evil.test/" } },
    });
    await screen.findByRole("button", { name: "Connect LinkedIn" });
    press("Connect LinkedIn");
    expect(
      await screen.findByText("Something went wrong. Try again."),
    ).toBeVisible();
    expect(assign).not.toHaveBeenCalled();
  });
});

describe("posting on the connected profile", () => {
  // Scenario: The text is shown before it is posted
  it("shows what goes out, and sends it on the second press only", async () => {
    const { sent } = open(standing(), {
      [POST]: standing({ state: "publishing" }),
    });
    await screen.findByRole("button", { name: "Publish in Portuguese" });
    press("Publish in Portuguese");
    expect(
      block().getByText(/profile of Ana Prado now, with the PDF in Portuguese/),
    ).toBeVisible();
    expect(block().getByText("Texto em português")).toBeVisible();
    expect(routes(sent)).toEqual([]);
    press("Post now");
    await waitFor(() => expect(routes(sent)).toEqual([POST]));
    expect(sent.find((each) => each.route === POST)?.body).toEqual({
      language: "pt",
      text: "Texto em português",
      looked: false,
    });
  });

  it("goes back without sending", async () => {
    const { sent } = open(standing());
    await screen.findByRole("button", { name: "Publish in Portuguese" });
    press("Publish in Portuguese");
    press("Back");
    expect(
      block().getByRole("button", { name: "Publish in Portuguese" }),
    ).toBeEnabled();
    expect(routes(sent)).toEqual([]);
  });

  it("posts nothing without a text", async () => {
    open(standing(), {}, { project: { linkedin_post_pt: "" } });
    expect(
      await screen.findByRole("button", { name: "Publish in Portuguese" }),
    ).toBeDisabled();
    expect(block().getByRole("button", { name: "Schedule" })).toBeDisabled();
  });

  // Scenario: A post is scheduled
  it("sends the picked time", async () => {
    const { sent } = open(standing(), {
      [POST]: standing({ state: "scheduled", scheduled_at: LATER }),
    });
    await screen.findByRole("button", { name: "Publish in Portuguese" });
    press("Schedule");
    expect(block().getByText(/at the chosen time/)).toBeVisible();
    expect(block().getByText("Texto em português")).toBeVisible();
    fireEvent.change(block().getByLabelText("Another date"), {
      target: { value: "2099-01-05" },
    });
    fireEvent.change(block().getByLabelText("Another time"), {
      target: { value: "09:00" },
    });
    press("Schedule at this time");
    await waitFor(() => expect(routes(sent)).toEqual([POST]));
    const body = sent.find((each) => each.route === POST)?.body as {
      at: string;
      language: string;
    };
    expect(new Date(body.at).toISOString()).toBe("2099-01-05T12:00:00.000Z");
    expect(body.language).toBe("pt");
  });

  // Scenario: A scheduled post is cancelled, also after the connection ended
  it.each([
    ["with a connection", PROFILE],
    ["after it ended", { ...PROFILE, ended: true }],
    ["without one", null],
  ])("cancels a scheduled post %s", async (_name, connection) => {
    const { sent } = open(
      standing({ state: "scheduled", scheduled_at: LATER }, connection),
      { [CANCEL]: standing({}, connection) },
    );
    expect(await screen.findByText(/^Scheduled for/)).toBeVisible();
    press("Cancel schedule");
    await waitFor(() => expect(routes(sent, "DELETE")).toEqual([CANCEL]));
  });
});

describe("how a post went", () => {
  // Scenario: The post is on LinkedIn
  it("links to it and offers no second press", async () => {
    const address = "https://www.linkedin.com/feed/update/urn:li:share:1/";
    open(standing({ state: "published", address }));
    expect(await screen.findByText("Published on LinkedIn")).toBeVisible();
    expect(block().getByRole("link", { name: "See post" })).toHaveAttribute(
      "href",
      address,
    );
    expect(block().queryByRole("button", { name: /Publish in/ })).toBeNull();
  });

  it("waits while a post is on its way or its time has come", async () => {
    open(
      standing({ state: "scheduled", scheduled_at: "2020-01-01T00:00:00Z" }),
    );
    expect(await screen.findByText(/^Publishing on LinkedIn/)).toBeVisible();
    expect(block().queryByRole("button", { name: /Publish in/ })).toBeNull();
    expect(block().queryByRole("button", { name: /Cancel/ })).toBeNull();
  });

  // Scenario: LinkedIn refuses the post
  it("says why it was not posted and offers another try", async () => {
    open(standing({ state: "failed", problem: "document_failed" }));
    expect(
      await screen.findByText(
        "It was not published. LinkedIn could not read the PDF.",
      ),
    ).toBeVisible();
    expect(block().getByRole("button", { name: "Try again" })).toBeEnabled();
  });

  // Scenario: Nobody knows whether it was posted
  it("leads to the profile before another try", async () => {
    const { sent } = open(standing({ state: "unknown" }), {
      [POST]: standing({ state: "publishing" }),
    });
    expect(await screen.findByText(/did not confirm/)).toBeVisible();
    expect(
      block().getAllByRole("link", { name: "Open LinkedIn" })[0],
    ).toHaveAttribute("href", expect.stringContaining("/in/me/"));
    press("It is not there, publish again");
    press("Post now");
    await waitFor(() => expect(routes(sent)).toEqual([POST]));
    expect(sent.find((each) => each.route === POST)?.body).toMatchObject({
      looked: true,
    });
  });

  // Scenario: The server refuses a press
  it("says a refusal in plain words", async () => {
    open(standing(), {
      [POST]: { status: 409, body: { detail: "text_not_saved" } },
    });
    await screen.findByRole("button", { name: "Publish in Portuguese" });
    press("Publish in Portuguese");
    press("Post now");
    expect(await screen.findByText(/^The text changed/)).toBeVisible();
  });
});

describe("how long the connection lasts", () => {
  // Scenario: The connection ends soon or ended
  it("warns before it ends", async () => {
    open(standing({}, { ...PROFILE, ends_soon: true }));
    expect(await screen.findByText(/ends on/)).toBeVisible();
    expect(
      block().getByRole("button", { name: "Connect again" }),
    ).toBeEnabled();
    expect(
      block().getByRole("button", { name: "Publish in Portuguese" }),
    ).toBeEnabled();
  });

  it("posts nothing after it ended", async () => {
    open(standing({}, { ...PROFILE, ended: true }));
    expect(
      await screen.findByText(/connection to the profile of Ana Prado ended/),
    ).toBeVisible();
    expect(block().queryByRole("button", { name: /Publish in/ })).toBeNull();
    expect(block().getByText("Post by hand")).toBeVisible();
  });

  it("disconnects", async () => {
    const { sent } = open(standing(), { [DISCONNECT]: { status: 204 } });
    await screen.findByRole("button", { name: "Disconnect" });
    press("Disconnect");
    await waitFor(() => expect(routes(sent, "DELETE")).toEqual([DISCONNECT]));
  });
});
