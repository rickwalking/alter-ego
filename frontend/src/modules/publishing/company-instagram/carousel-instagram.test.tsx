/** Gherkin: tests/features/company-instagram-ae0818.feature */
import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import pt from "@/i18n/locales/pt.json";
import { CarouselInstagramBlock } from "../index";
import { server } from "@/test/mocks/server";

vi.unmock("next-intl");

const { carousel: COPY, problems } = pt.companyInstagram;
const URL = "*/api/carousels/p-1/company-instagram";
const READY = {
  account_name: "padaria.do.ze",
  automatic: false,
  refusal: null,
  missing: [],
  insured: null,
  state: null,
  scheduled: false,
  due_at: null,
  problem: null,
  permalink: null,
  published_at: null,
};
const POST = "https://www.instagram.com/p/abc/";
const PLANNED = {
  ...READY,
  state: "waiting",
  scheduled: true,
  due_at: "2027-01-05T13:00:00Z",
};
let stored: Record<string, unknown>;
let plans: unknown[];

const button = (name: string): HTMLElement =>
  screen.getByRole("button", { name });

function show(unsaved = false): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <NextIntlClientProvider
      locale="pt"
      timeZone="America/Sao_Paulo"
      messages={pt}
    >
      <QueryClientProvider client={client}>
        <CarouselInstagramBlock
          projectId="p-1"
          unsaved={unsaved}
          cover={null}
          caption="Legenda"
        />
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
}

beforeEach(() => {
  stored = READY;
  plans = [];
  server.use(
    http.get(URL, () => HttpResponse.json(stored)),
    http.post(URL, () => {
      stored = { ...READY, state: "waiting", due_at: "2027-01-02T10:00:00Z" };
      return HttpResponse.json(stored, { status: 202 });
    }),
    http.put(URL, async ({ request }) => {
      plans.push(await request.json());
      stored = PLANNED;
      return HttpResponse.json(stored);
    }),
    http.delete(URL, () => {
      stored = { ...READY, state: "left_out" };
      return HttpResponse.json(stored);
    }),
  );
});

describe("a carousel on the company's Instagram", () => {
  // Scenario: Publish from the review page
  it("is published, and then shows its link", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    show();
    expect(await screen.findByText(/^Vai para @padaria\.do\.ze/)).toBeVisible();
    fireEvent.click(button(COPY.now));
    fireEvent.click(button(pt.companyInstagram.confirm.yes));
    expect(await screen.findByText(COPY.publishing)).toBeVisible();
    stored = { ...READY, state: "published", permalink: POST };
    await vi.advanceTimersByTimeAsync(5000);
    expect(await screen.findByText(COPY.published)).toBeVisible();
    expect(screen.getByRole("link", { name: COPY.see })).toHaveAttribute(
      "href",
      POST,
    );
    expect(screen.queryByRole("button")).toBeNull();
    vi.useRealTimers();
  });

  // Scenario: Plan from the review page
  it("is planned, moved and cancelled", async () => {
    show();
    await userEvent.click(
      await screen.findByRole("button", { name: COPY.plan }),
    );
    expect(button(COPY.planConfirm)).toBeDisabled();
    fireEvent.change(screen.getByLabelText(COPY.day), {
      target: { value: "2027-01-05" },
    });
    fireEvent.change(screen.getByLabelText(COPY.time), {
      target: { value: "10:00" },
    });
    await userEvent.click(button(COPY.planConfirm));
    expect(
      await screen.findByText(/^Agendado para .*05\/01.*10:00/),
    ).toBeVisible();
    expect(plans).toEqual([{ at: "2027-01-05T13:00:00.000Z" }]);
    await userEvent.click(button(COPY.move));
    await userEvent.click(button(COPY.close));
    await userEvent.click(button(COPY.cancel));
    expect(
      await screen.findByRole("button", { name: COPY.plan }),
    ).toBeVisible();
    expect(screen.queryByText(/^Agendado/)).toBeNull();
  });

  // Scenario: Plan from the review page
  it("says why a time is refused", async () => {
    server.use(
      http.put(URL, () =>
        HttpResponse.json(
          { detail: "publish_time_past", code: "publish_time_past" },
          { status: 422 },
        ),
      ),
    );
    stored = PLANNED;
    show();
    await userEvent.click(
      await screen.findByRole("button", { name: COPY.move }),
    );
    fireEvent.change(screen.getByLabelText(COPY.day), {
      target: { value: "2020-01-05" },
    });
    fireEvent.change(screen.getByLabelText(COPY.time), {
      target: { value: "10:00" },
    });
    await userEvent.click(button(COPY.planConfirm));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      problems.publish_time_past,
    );
  });

  // Scenario: What is in the way on the review page
  // Scenario: A company that may not publish
  it.each([
    ["instagram_not_connected", true],
    ["instagram_token_expired_or_invalid", true],
    ["carousel_made_before_publishing", false],
    ["company_claims_need_a_check", false],
  ] as const)("says %s and leads on", async (refusal, leads) => {
    stored = { ...READY, account_name: null, refusal };
    show();
    expect(await screen.findByText(problems[refusal])).toBeVisible();
    const link = screen.queryByRole("link", { name: COPY.connect });
    expect(link !== null).toBe(leads);
    expect(screen.queryByRole("button")).toBeNull();
  });

  // Scenario: A post that failed
  it.each([
    ["instagram_daily_limit", true],
    ["perhaps_published", false],
  ] as const)("says why it failed for %s", async (problem, again) => {
    stored = { ...READY, state: "failed", problem };
    show();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      problems[problem],
    );
    expect(screen.queryByRole("button", { name: COPY.again }) !== null).toBe(
      again,
    );
  });

  it("tells that it tries again by itself", async () => {
    stored = {
      ...READY,
      state: "waiting",
      problem: "instagram_not_answering",
      due_at: "2027-01-02T10:00:00Z",
    };
    show();
    expect(await screen.findByText(COPY.triesAgain)).toBeVisible();
  });

  it("waits for texts that are not saved", async () => {
    show(true);
    expect(
      await screen.findByRole("button", { name: COPY.now }),
    ).toBeDisabled();
    expect(button(COPY.plan)).toBeDisabled();
  });

  it("offers to load it again", async () => {
    server.use(http.get(URL, () => new HttpResponse(null, { status: 500 })));
    show();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      pt.loadProblem.companyPublication,
    );
  });
});
