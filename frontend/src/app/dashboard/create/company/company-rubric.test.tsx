/** Gherkin: tests/features/company-rubrics-ae0816.feature */
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import pt from "@/i18n/locales/pt.json";
import { ApiError } from "@/lib/api-client";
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
const LIST = "*/api/business-profile/rubrics";
const OWN = {
  id: "7c0f2f0e-3f0c-4a4e-8a3e-0d4f5f6a7b8c",
  name: "Textos curtos",
  description: null,
  criteria: [{ id: "c1" }, { id: "c2" }],
  is_default: false,
  created_at: "2027-01-01T10:00:00Z",
};
const STUDIO = { ...OWN, id: "studio", name: "studio c-1", is_default: true };
let items: unknown[];
let asked: number;

const radio = (name: string): HTMLElement =>
  screen.getByRole("radio", { name: new RegExp(`^${name}`) });

async function open(company: string | null = "c-1"): Promise<void> {
  render(
    <NextIntlClientProvider locale="pt" messages={pt}>
      <QueryClientProvider client={new QueryClient()}>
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

async function create(): Promise<unknown> {
  await userEvent.click(screen.getByRole("button", { name: COPY.submit }));
  await waitFor(() => expect(m.create).toHaveBeenCalledOnce());
  return m.create.mock.lastCall?.[0];
}

beforeEach(() => {
  m.create.mockReset().mockResolvedValue({ id: "new-id" });
  items = [STUDIO, OWN];
  asked = 0;
  server.use(
    http.get(LIST, () => {
      asked += 1;
      return HttpResponse.json({ items, total: items.length });
    }),
  );
});

describe("the rubric in a company's create form", () => {
  // Scenario: The choice in the create form
  it("starts with the studio's rubric and sends nothing about it", async () => {
    await open();
    expect(await screen.findByText(/^2 critérios\.$/)).toBeVisible();
    expect(radio(COPY.rubric.studioName)).toBeChecked();
    expect(screen.queryByText("studio c-1")).toBeNull();
    expect(await create()).not.toHaveProperty("rubric_id");
  });

  // Scenario: The choice in the create form
  it("sends the company's own rubric when it is chosen", async () => {
    await open();
    await userEvent.click(
      await screen.findByRole("radio", { name: /^Textos/ }),
    );
    expect(await create()).toMatchObject({ rubric_id: OWN.id });
  });

  it("says so when the chosen rubric is gone", async () => {
    const refusal = Object.assign(new ApiError(422, "refused"), {
      detail: "rubric_not_found",
    });
    m.create.mockRejectedValue(refusal);
    await open();
    await userEvent.click(
      await screen.findByRole("radio", { name: /^Textos/ }),
    );
    await create();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      pt.create.errors.rubricGone,
    );
  });

  // Scenario: No rubrics yet, or none could be read
  it("creates with the studio's when there is no other", async () => {
    items = [STUDIO];
    await open();
    expect(radio(COPY.rubric.studioName)).toBeChecked();
    expect(
      screen.getByRole("link", { name: COPY.rubric.link }),
    ).toHaveAttribute("href", "/dashboard/rubrics");
    expect(await create()).not.toHaveProperty("rubric_id");
  });

  // Scenario: No rubrics yet, or none could be read
  it("creates with the studio's when the list fails, and can read it again", async () => {
    server.use(
      http.get(LIST, () => HttpResponse.json({}, { status: 500 }), {
        once: true,
      }),
    );
    await open();
    expect(await screen.findByText(COPY.rubric.failed)).toBeVisible();
    expect(screen.getByRole("button", { name: COPY.submit })).toBeEnabled();
    await userEvent.click(
      screen.getByRole("button", { name: COPY.rubric.retry }),
    );
    expect(await screen.findByRole("radio", { name: /^Textos/ })).toBeVisible();
    expect(screen.queryByText(COPY.rubric.failed)).toBeNull();
  });

  it("finds a rubric made in another tab", async () => {
    items = [STUDIO];
    await open();
    await waitFor(() => expect(asked).toBe(1));
    items = [STUDIO, OWN];
    fireEvent.focus(window);
    expect(await screen.findByRole("radio", { name: /^Textos/ })).toBeVisible();
  });

  it("does not ask in a studio that is an installation of its own", async () => {
    await open(null);
    expect(screen.queryByText(COPY.rubric.label)).toBeNull();
    expect(asked).toBe(0);
  });
});
