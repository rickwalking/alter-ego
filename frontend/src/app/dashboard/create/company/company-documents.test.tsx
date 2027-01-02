/** Gherkin: tests/features/company-knowledge-ae0817.feature */
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import pt from "@/i18n/locales/pt.json";
import { INSURANCE_PROFILE } from "@/test/company-profile";
import { server } from "@/test/mocks/server";
import { CompanyCreateForm } from "./company-create-form";

const m = vi.hoisted(() => ({
  create: vi.fn<(payload: unknown) => Promise<{ id: string }>>(),
}));

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("@/modules/editorial", () => ({
  useCreateCarousel: () => ({ mutateAsync: m.create, isPending: false }),
}));
vi.mock("@/modules/studio-team", () => ({
  AutopilotDefaultSwitch: () => null,
}));

const COPY = pt.companyCreate;
const SENT = "company_documents";
const DOCUMENT = {
  id: "d-1",
  title: "Manual",
  kind: "txt",
  pages: null,
  characters: 9,
  state: "ready",
  created_at: "2027-01-01T10:00:00Z",
};
let answer: () => Response;
let asked: number;

const list = (count: number): Response =>
  HttpResponse.json({
    items: Array.from({ length: count }, (_, at) => ({
      ...DOCUMENT,
      id: `d-${at}`,
    })),
    total: count,
    limits: { documents: 20, megabytes: 5, pages: 200 },
  });
const theSwitch = (): Promise<HTMLElement> =>
  screen.findByRole("switch", { name: COPY.documents.label });

async function open(company: string | null = "c-1"): Promise<void> {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <NextIntlClientProvider locale="pt" messages={pt}>
      <QueryClientProvider client={client}>
        <DeploymentProvider personal={false} company={company}>
          <CompanyCreateForm profile={INSURANCE_PROFILE} />
        </DeploymentProvider>
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
  await userEvent.type(
    screen.getByRole("textbox", { name: COPY.topicLabel }),
    "Carência",
  );
}

async function created(): Promise<unknown> {
  await userEvent.click(screen.getByRole("button", { name: COPY.submit }));
  await waitFor(() => expect(m.create).toHaveBeenCalledOnce());
  return m.create.mock.lastCall?.[0];
}

beforeEach(() => {
  m.create.mockReset().mockResolvedValue({ id: "new-id" });
  asked = 0;
  answer = () => list(2);
  server.use(
    http.get("*/api/business-profile/rubrics", () =>
      HttpResponse.json({ items: [], total: 0 }),
    ),
    http.get("*/api/business-profile/documents", () => {
      asked += 1;
      return answer();
    }),
  );
});

describe("the documents in a company's create form", () => {
  // Scenario: The documents in the create form
  it("are used without being sent", async () => {
    await open();
    expect(await theSwitch()).toBeChecked();
    expect(
      screen.getByText(
        "A pesquisa procura o tema nos 2 documentos da empresa.",
      ),
    ).toBeVisible();
    expect(await created()).not.toHaveProperty(SENT);
  });

  // Scenario: The documents in the create form
  it("can be turned off, and on again", async () => {
    await open();
    await userEvent.click(await theSwitch());
    expect(screen.getByText(COPY.documents.off)).toBeVisible();
    await userEvent.click(await theSwitch());
    await userEvent.click(await theSwitch());
    expect(await created()).toHaveProperty(SENT, false);
  });

  // Scenario: The create form without documents
  it.each([
    ["has none", () => list(0)],
    ["fails", () => new HttpResponse(null, { status: 500 })],
  ])("asks nothing when the list %s", async (_case, given) => {
    answer = given;
    await open();
    await waitFor(() => expect(asked).toBe(1));
    expect(screen.queryByRole("switch")).toBeNull();
    expect(await created()).not.toHaveProperty(SENT);
  });

  it("is not read outside a company", async () => {
    await open(null);
    expect(await created()).not.toHaveProperty(SENT);
    expect(asked).toBe(0);
  });
});
