/** Gherkin: tests/features/company-screens-ae0803.feature */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import en from "@/i18n/locales/en.json";
import { ApiError } from "@/lib/api-client";
import { fireEvent, render, screen, waitFor, within } from "@/test/utils";
import { LIMITS_PRESETS } from "./constants";
import { CompaniesPage, CompanyLimitsPage, InvitePage } from "./index";
import { ANA, COMPANIES, LINK, sentBody } from "./test-data";

const { apiCall, apiCallNoContent } = vi.hoisted(() => ({
  apiCall:
    vi.fn<
      (url: string, schema: unknown, init?: RequestInit) => Promise<unknown>
    >(),
  apiCallNoContent: vi.fn<(url: string, init?: RequestInit) => Promise<void>>(),
}));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall,
  apiCallNoContent,
}));

const T = en.studioCompanies;
const STUDIO = "https://studio.example.com";
const writeText = vi.fn<(text: string) => Promise<void>>();

function changes(): readonly unknown[][] {
  return apiCall.mock.calls.filter(([, , init]) => init);
}

/** The list answers with the companies; every change with `answer`. */
function answering(answer: () => Promise<unknown>, seen = COMPANIES): void {
  apiCall.mockImplementation((_url, _schema, init) =>
    init ? answer() : Promise.resolve(seen),
  );
}

function button(name: string): HTMLElement {
  return screen.getByRole("button", { name });
}

function named(template: string, name: string): string {
  return template.replace(/\{\w+\}/, name);
}

beforeEach(() => {
  apiCall.mockReset();
  apiCallNoContent.mockReset().mockResolvedValue(undefined);
  writeText.mockReset().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", {
    value: { writeText },
    configurable: true,
  });
});

describe("the companies", () => {
  // Scenario: The owner sees every company
  it("shows what each one used and who was invited", async () => {
    answering(() => Promise.resolve(null));
    render(<CompaniesPage studioAddress={null} />);
    const row = (await screen.findByText(ANA.name)).closest("li");
    expect(row).toHaveTextContent("4 of 5");
    expect(row).toHaveTextContent("2 of 20");
    expect(row).toHaveTextContent("9, no limit");
    expect(row).not.toHaveTextContent(T.list.paused);
    const invited = screen.getByText("Bia Doces").closest("li");
    expect(invited).toHaveTextContent("bia@example.com");
    expect(invited).toHaveTextContent("Not in yet");
    expect(
      screen.getByRole("link", { name: named(T.list.limitsOf, ANA.name) }),
    ).toHaveAttribute("href", `/admin/companies/${ANA.key}`);
    expect(screen.getByRole("link", { name: T.list.invite })).toHaveAttribute(
      "href",
      "/admin/companies/invite",
    );
  });

  it("marks a paused company and an invitation that is over", async () => {
    answering(() => Promise.resolve(null), {
      ...COMPANIES,
      companies: [{ ...ANA, limits: { ...ANA.limits, paused: true } }],
      waiting: COMPANIES.waiting.map((waiting) => ({
        ...waiting,
        expires_at: "2020-01-05T12:00:00Z",
      })),
    });
    render(<CompaniesPage studioAddress={null} />);
    expect(await screen.findByText(T.list.paused)).toBeInTheDocument();
    expect(screen.getByText(/The invitation expired/)).toBeInTheDocument();
  });

  // Scenario: Nobody was invited yet
  it("says how to begin", async () => {
    answering(() => Promise.resolve(null), {
      ...COMPANIES,
      companies: [],
      waiting: [],
    });
    render(<CompaniesPage studioAddress={null} />);
    expect(await screen.findByText(T.list.empty)).toBeInTheDocument();
  });

  it("offers to read them again after a failure", async () => {
    apiCall.mockRejectedValueOnce(new Error("down"));
    render(<CompaniesPage studioAddress={null} />);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    answering(() => Promise.resolve(null));
    fireEvent.click(screen.getByRole("button"));
    expect(await screen.findByText(ANA.name)).toBeInTheDocument();
  });

  // Scenario: Another link or no invitation
  it("makes another link for who did not come in", async () => {
    answering(() => Promise.resolve(LINK));
    render(<CompaniesPage studioAddress={STUDIO} />);
    fireEvent.click(
      await screen.findByRole("button", {
        name: named(T.waiting.renewOf, "Bia Doces"),
      }),
    );
    expect(await screen.findByLabelText(T.link.label)).toHaveValue(
      `${STUDIO}/convite#${LINK.token}`,
    );
    expect(changes()[0]?.[0]).toBe(API_ENDPOINTS.COMPANY_INVITATION(LINK.key));
  });

  it("takes an invitation back only after a question", async () => {
    answering(() => Promise.resolve(LINK));
    render(<CompaniesPage studioAddress={null} />);
    fireEvent.click(
      await screen.findByRole("button", {
        name: named(T.waiting.withdrawOf, "Bia Doces"),
      }),
    );
    expect(apiCallNoContent).not.toHaveBeenCalled();
    fireEvent.click(
      within(screen.getByRole("dialog")).getByRole("button", {
        name: T.waiting.withdraw,
      }),
    );
    await waitFor(() =>
      expect(apiCallNoContent).toHaveBeenCalledWith(
        API_ENDPOINTS.COMPANY_INVITATION(LINK.key),
        { method: "DELETE" },
      ),
    );
    await waitFor(() =>
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
    );
  });
});

describe("the limits of a company", () => {
  const FIELDS = T.limits.fields;

  // Scenario: The owner changes the limits of a company
  it("sends exactly what was set", async () => {
    answering(() => Promise.resolve(ANA.limits));
    render(<CompanyLimitsPage companyKey={ANA.key} />);
    const perDay = await screen.findByLabelText(FIELDS.carousels_per_day.name);
    fireEvent.change(perDay, { target: { value: "7 a day" } });
    fireEvent.click(button(named(T.limits.more, FIELDS.images_per_day.name)));
    fireEvent.click(
      button(named(T.limits.openOf, FIELDS.carousels_per_month.name)),
    );
    fireEvent.click(
      button(named(T.limits.limitOf, FIELDS.requests_per_day.name)),
    );
    fireEvent.click(screen.getByRole("switch"));
    fireEvent.click(button(T.limits.save));
    expect(await screen.findByText(T.limits.saved)).toBeInTheDocument();
    const [change] = changes();
    expect(change?.[0]).toBe(API_ENDPOINTS.COMPANY_LIMITS(ANA.key));
    expect(sentBody(change)).toEqual({
      carousels_per_day: 7,
      carousels_per_month: null,
      images_per_day: 21,
      requests_per_day: 50,
      people: 5,
      autopilot: false,
      paused: false,
    });
  });

  it("keeps a number between nothing and the most the studio takes", async () => {
    answering(() => Promise.resolve(ANA.limits));
    render(<CompanyLimitsPage companyKey={ANA.key} />);
    const field = await screen.findByLabelText(FIELDS.carousels_per_day.name);
    fireEvent.change(field, { target: { value: "" } });
    expect(field).toHaveValue("0");
    expect(
      button(named(T.limits.less, FIELDS.carousels_per_day.name)),
    ).toBeDisabled();
    fireEvent.change(field, { target: { value: "99999999" } });
    expect(field).toHaveValue("10000");
  });

  it("says that the limits were not saved", async () => {
    answering(() => Promise.reject(new Error("down")));
    render(<CompanyLimitsPage companyKey={ANA.key} />);
    fireEvent.click(await screen.findByRole("button", { name: T.limits.save }));
    expect(await screen.findByText(T.limits.failed)).toBeInTheDocument();
  });

  // Scenario: The limits of all together
  it("has no people, autopilot or pause for all together", async () => {
    answering(() => Promise.resolve(ANA.limits));
    render(<CompanyLimitsPage companyKey="all" />);
    expect(await screen.findByText(T.limits.titleTogether)).toBeInTheDocument();
    expect(screen.queryByLabelText(FIELDS.people.name)).toBeNull();
    expect(screen.queryByRole("switch")).toBeNull();
    expect(screen.queryByRole("button", { name: T.pause.pause })).toBeNull();
  });

  it("says that there is no such company", async () => {
    answering(() => Promise.resolve(null));
    render(<CompanyLimitsPage companyKey="c-nobody" />);
    expect(
      await screen.findByText(T.limits.unknown, { exact: false }),
    ).toBeInTheDocument();
  });

  // Scenario: The owner pauses a company
  it("pauses after a question and changes nothing else", async () => {
    answering(() => Promise.resolve(ANA.limits));
    render(<CompanyLimitsPage companyKey={ANA.key} />);
    fireEvent.click(await screen.findByRole("button", { name: T.pause.pause }));
    expect(changes()).toHaveLength(0);
    fireEvent.click(
      within(screen.getByRole("dialog")).getByRole("button", {
        name: T.pause.pause,
      }),
    );
    await waitFor(() => expect(changes()).toHaveLength(1));
    expect(sentBody(changes()[0])).toEqual({ ...ANA.limits, paused: true });
  });

  it("opens a paused company again without a question", async () => {
    const paused = { ...ANA, limits: { ...ANA.limits, paused: true } };
    answering(() => Promise.resolve(ANA.limits), {
      ...COMPANIES,
      companies: [paused],
    });
    render(<CompanyLimitsPage companyKey={ANA.key} />);
    fireEvent.click(
      await screen.findByRole("button", { name: T.pause.resume }),
    );
    await waitFor(() => expect(changes()).toHaveLength(1));
    expect(sentBody(changes()[0])).toEqual({ ...ANA.limits, paused: false });
  });
});

describe("inviting somebody", () => {
  function fill(): void {
    fireEvent.change(screen.getByLabelText(T.invite.name), {
      target: { value: "Bia Doces" },
    });
    fireEvent.change(screen.getByLabelText(T.invite.email), {
      target: { value: "bia@example.com" },
    });
  }

  // Scenario: The owner invites somebody
  it("shows the link to send and copies it", async () => {
    answering(() => Promise.resolve(LINK));
    render(<InvitePage studioAddress={STUDIO} />);
    fill();
    fireEvent.change(screen.getByLabelText(T.invite.limits), {
      target: { value: "normal" },
    });
    fireEvent.click(button(T.invite.submit));
    const address = `${STUDIO}/convite#${LINK.token}`;
    expect(await screen.findByLabelText(T.link.label)).toHaveValue(address);
    expect(sentBody(changes()[0])).toEqual({
      name: "Bia Doces",
      email: "bia@example.com",
      limits: LIMITS_PRESETS.normal,
    });
    fireEvent.click(button(T.link.copy));
    expect(
      await screen.findByRole("button", { name: T.link.copied }),
    ).toBeInTheDocument();
    expect(writeText).toHaveBeenCalledWith(address);
  });

  it("uses the address the owner is on, and says when it cannot copy", async () => {
    answering(() => Promise.resolve(LINK));
    writeText.mockRejectedValue(new Error("denied"));
    render(<InvitePage studioAddress={null} />);
    fill();
    fireEvent.click(button(T.invite.submit));
    expect(await screen.findByLabelText(T.link.label)).toHaveValue(
      `${window.location.origin}/convite#${LINK.token}`,
    );
    fireEvent.click(button(T.link.copy));
    expect(await screen.findByText(T.link.copyFailed)).toBeInTheDocument();
  });

  it("lets each limit be chosen", async () => {
    answering(() => Promise.resolve(LINK));
    render(<InvitePage studioAddress={null} />);
    fill();
    fireEvent.change(screen.getByLabelText(T.invite.limits), {
      target: { value: "own" },
    });
    fireEvent.change(screen.getByLabelText(T.limits.fields.people.name), {
      target: { value: "1" },
    });
    fireEvent.click(button(T.invite.submit));
    await waitFor(() => expect(changes()).toHaveLength(1));
    expect(sentBody(changes()[0])).toMatchObject({
      limits: { ...LIMITS_PRESETS.test, people: 1 },
    });
  });

  // Scenario: An invitation that is not possible
  it.each([
    [409, "user_email_exists", T.invite.problems.user_email_exists],
    [422, undefined, T.invite.problems.wrongAnswer],
    [429, undefined, T.invite.problems.tooOften],
    [500, undefined, T.invite.problems.failed],
  ])("says why after %s %s", async (status, code, text) => {
    answering(() => Promise.reject(new ApiError(status, "no", code)));
    render(<InvitePage studioAddress={null} />);
    fill();
    fireEvent.click(button(T.invite.submit));
    expect(await screen.findByRole("alert")).toHaveTextContent(text);
    expect(screen.getByLabelText(T.invite.name)).toHaveValue("Bia Doces");
  });
});
