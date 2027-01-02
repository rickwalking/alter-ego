/** Gherkin: tests/features/company-instagram-ae0818.feature */
import { render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { CompanyInstagramNotice, CompanyInstagramPage } from "../index";
import { server } from "@/test/mocks/server";

vi.unmock("next-intl");
const nav = vi.hoisted(() => ({ path: "/dashboard/create" }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  usePathname: () => nav.path,
}));

const COPY = pt.companyInstagram;
const URL = "*/api/business-profile/instagram";
const TOKEN = `IGAA${"x".repeat(60)}`;
const DAY = 24 * 60 * 60 * 1000;
const NONE = {
  connected: false,
  account_name: null,
  connected_by: null,
  connected_at: null,
  expires_at: null,
  automatic: false,
  problem: null,
  renewal_problem: null,
  refusal: null,
  missing: [],
};
const inDays = (days: number): string =>
  new Date(Date.now() + days * DAY).toISOString();
const connection = () => ({
  ...NONE,
  connected: true,
  account_name: "padaria.do.ze",
  connected_by: "Ana",
  connected_at: "2027-01-02T15:00:00Z",
  expires_at: inDays(50),
});
let stored: Record<string, unknown>;
let bodies: unknown[];
let refuses: { status: number; code?: string } | null;

const button = (name: string): HTMLElement =>
  screen.getByRole("button", { name });
const refused = (): Response | null =>
  refuses &&
  HttpResponse.json(
    { detail: refuses.code, code: refuses.code },
    { status: refuses.status },
  );

function show(
  children: React.ReactNode = <CompanyInstagramPage />,
  company: string | null = "c-1",
  locale: "pt" | "en" = "pt",
): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <NextIntlClientProvider
      locale={locale}
      timeZone="America/Sao_Paulo"
      messages={locale === "pt" ? pt : en}
    >
      <QueryClientProvider client={client}>
        <DeploymentProvider personal={company === null} company={company}>
          {children}
        </DeploymentProvider>
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
}

async function pasteAndCheck(): Promise<void> {
  await userEvent.type(await screen.findByLabelText(COPY.connect.label), TOKEN);
  await userEvent.click(button(COPY.connect.check));
}

beforeEach(() => {
  nav.path = "/dashboard/create";
  stored = NONE;
  bodies = [];
  refuses = null;
  server.use(
    http.get(URL, () => HttpResponse.json(stored)),
    http.post(`${URL}/check`, async ({ request }) => {
      bodies.push(await request.json());
      return (
        refused() ??
        HttpResponse.json({ account_id: "17", account_name: "padaria.do.ze" })
      );
    }),
    http.put(URL, async ({ request }) => {
      bodies.push(await request.json());
      const no = refused();
      if (no) return no;
      stored = connection();
      return HttpResponse.json(stored);
    }),
    http.put(`${URL}/automatic`, async ({ request }) => {
      const body = (await request.json()) as { automatic: boolean };
      const no = refused();
      if (no) return no;
      stored = { ...stored, ...body };
      return HttpResponse.json(stored);
    }),
    http.delete(URL, () => {
      stored = NONE;
      return new HttpResponse(null, { status: 204 });
    }),
  );
});

describe("the page of the connection", () => {
  // Scenario: The guide
  it.each([
    ["pt", pt],
    ["en", en],
  ] as const)("explains each step in %s", async (locale, texts) => {
    show(<CompanyInstagramPage />, "c-1", locale);
    const { guide, connect, limits } = texts.companyInstagram;
    expect(await screen.findByText(guide.title)).toBeVisible();
    for (const step of [
      "account",
      "app",
      "product",
      "people",
      "token",
    ] as const)
      expect(screen.getByText(guide[step].body)).toBeVisible();
    expect(screen.getByText(connect.hint)).toBeVisible();
    expect(screen.getByText(limits.posts)).toBeVisible();
    expect(screen.getByRole("link", { name: guide.official })).toHaveAttribute(
      "href",
      expect.stringContaining("developers.facebook.com"),
    );
  });

  // Scenario: The account is shown before it is connected
  it("names the account, connects it and forgets the token", async () => {
    show();
    expect(await screen.findByLabelText(COPY.connect.label)).toHaveAttribute(
      "type",
      "password",
    );
    expect(button(COPY.connect.check)).toBeDisabled();
    await pasteAndCheck();
    expect(await screen.findByText("@padaria.do.ze")).toBeVisible();
    expect(stored).toBe(NONE);
    await userEvent.click(button(COPY.connect.confirm));
    expect(
      await screen.findByRole("heading", { name: "@padaria.do.ze" }),
    ).toBeVisible();
    expect(bodies).toEqual([
      { token: TOKEN },
      { token: TOKEN, account_id: "17" },
    ]);
    expect(screen.queryByLabelText(COPY.connect.label)).toBeNull();
    expect(document.body.innerHTML).not.toContain(TOKEN);
  });

  it("takes another token instead", async () => {
    show();
    await pasteAndCheck();
    await userEvent.click(
      await screen.findByRole("button", { name: COPY.connect.other }),
    );
    expect(screen.getByLabelText(COPY.connect.label)).toHaveValue("");
    expect(screen.queryByText("@padaria.do.ze")).toBeNull();
  });

  // Scenario: A token that is refused
  it.each([
    [422, "instagram_token_of_another_kind"],
    [422, "instagram_token_expired_or_invalid"],
    [422, "instagram_permission_missing"],
    [422, "instagram_account_is_personal"],
    [503, "instagram_not_answering"],
  ] as const)("says why for %s %s", async (status, code) => {
    refuses = { status, code };
    show();
    await pasteAndCheck();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      COPY.problems[code],
    );
    refuses = null;
    await userEvent.type(screen.getByLabelText(COPY.connect.label), "x");
    expect(screen.queryByRole("alert")).toBeNull();
  });

  // Scenario: A token that is refused
  it.each([
    [429, undefined, COPY.problems.tooOften],
    [500, "something_new", COPY.problems.unknown],
  ])("has a text for %s too", async (status, code, text) => {
    refuses = { status, code };
    show();
    await pasteAndCheck();
    expect(await screen.findByRole("alert")).toHaveTextContent(text);
  });

  // Scenario: The connected account
  it("shows who connected it, and replaces or removes it", async () => {
    stored = connection();
    show();
    expect(
      await screen.findByText("Conectada por Ana em 2 de janeiro de 2027."),
    ).toBeVisible();
    await userEvent.click(button(COPY.connection.replace));
    expect(screen.getByLabelText(COPY.connect.label)).toBeVisible();
    await userEvent.click(button(COPY.connect.cancel));
    expect(screen.queryByLabelText(COPY.connect.label)).toBeNull();

    await userEvent.click(button(COPY.connection.disconnect));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/o que está agendado não sai/)).toBeVisible();
    await userEvent.click(
      dialog.getByRole("button", { name: COPY.connection.disconnect }),
    );
    expect(await screen.findByLabelText(COPY.connect.label)).toBeVisible();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  // Scenario: Automatic publishing
  // Scenario: Ask before it publishes by itself
  it("is off until the company turns it on", async () => {
    stored = connection();
    show();
    const control = await screen.findByRole("switch");
    expect(control).not.toBeChecked();
    for (const text of [
      COPY.automatic.about,
      COPY.automatic.before,
      COPY.automatic.off,
    ])
      expect(screen.getByText(text)).toBeVisible();
    await userEvent.click(control);
    expect(
      await screen.findByText("Publicar sozinho em @padaria.do.ze?"),
    ).toBeVisible();
    expect(screen.getByText(COPY.automatic.consequence)).toBeVisible();
    await userEvent.click(button(COPY.automatic.keepOff));
    expect(control).not.toBeChecked();
    await userEvent.click(control);
    await userEvent.click(button(COPY.automatic.turnOn));
    expect(await screen.findByText(COPY.automatic.on)).toBeVisible();
    refuses = { status: 409, code: "instagram_not_connected" };
    await userEvent.click(control);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      COPY.problems.instagram_not_connected,
    );
    expect(control).toBeChecked();
  });

  // Scenario: A company that may not publish
  it("says why an insurer cannot publish, and still connects it", async () => {
    stored = { ...connection(), refusal: "company_claims_need_a_check" };
    show();
    expect(
      await screen.findByText(COPY.problems.company_claims_need_a_check),
    ).toBeVisible();
    expect(screen.getByRole("switch")).toBeDisabled();
    expect(button(COPY.connection.replace)).toBeEnabled();
  });

  it("offers to load it again", async () => {
    server.use(http.get(URL, () => new HttpResponse(null, { status: 500 })));
    show();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      pt.loadProblem.companyInstagram,
    );
    server.use(http.get(URL, () => HttpResponse.json(NONE)));
    await userEvent.click(button(pt.loadProblem.retry));
    expect(await screen.findByText(COPY.guide.title)).toBeVisible();
  });
});

describe("the notice on the pages of the studio", () => {
  // Scenario: A connection that needs attention
  it.each([
    [
      { problem: "instagram_token_expired_or_invalid" },
      COPY.problems.instagram_token_expired_or_invalid,
    ],
    [
      { expires_at: inDays(3.5) },
      "A conexão com o Instagram vale só mais 4 dias.",
    ],
    [{ renewal_problem: "instagram_not_answering" }, COPY.attention.renewal],
  ])("tells %o", async (change, text) => {
    stored = { ...connection(), ...change };
    show(<CompanyInstagramNotice />);
    const notice = within(
      await screen.findByRole("complementary", { name: COPY.attention.label }),
    );
    expect(notice.getByText(text, { exact: false })).toBeVisible();
    expect(
      notice.getByRole("link", { name: COPY.attention.open }),
    ).toHaveAttribute("href", "/dashboard/instagram");
  });

  // Scenario: A connection that needs attention
  it("is silent when all is well, on its own page and for the owner", async () => {
    const asked = vi.fn();
    server.use(
      http.get(URL, () => {
        asked();
        return HttpResponse.json(stored);
      }),
    );
    stored = connection();
    show(<CompanyInstagramNotice />);
    await waitFor(() => expect(asked).toHaveBeenCalledTimes(1));
    nav.path = "/dashboard/instagram";
    stored = { ...connection(), problem: "instagram_permission_missing" };
    show(<CompanyInstagramNotice />);
    await waitFor(() => expect(asked).toHaveBeenCalledTimes(2));
    nav.path = "/dashboard/create";
    show(<CompanyInstagramNotice />, null);
    expect(screen.queryByRole("complementary")).toBeNull();
    expect(asked).toHaveBeenCalledTimes(2);
  });
});
