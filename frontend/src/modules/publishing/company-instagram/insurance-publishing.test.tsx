/** Gherkin: tests/features/insurance-publishing-ae0819.feature */
import { fireEvent, render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import pt from "@/i18n/locales/pt.json";
import { CarouselInstagramBlock } from "../index";
import { server } from "@/test/mocks/server";

vi.unmock("next-intl");

const COPY = pt.companyInstagram;
const URL = "*/api/carousels/p-1/company-instagram";
const CREATED = "c-000000000001";
const APPROVAL = {
  id: "a-1",
  proof: { name: "email.pdf", size: 9 },
  insurer: "Seguradora de Teste",
  approver_name: "Pessoa de Teste",
  approver_role: "Compliance",
  approved_on: "2027-01-02",
  recorded_by: "Ana",
  recorded_at: "2027-01-02T10:00:00Z",
  current: true,
};
const INSURED = {
  content: "hash-1",
  insurer: APPROVAL.insurer,
  approver_name: APPROVAL.approver_name,
  approver_role: APPROVAL.approver_role,
  refused: [],
  approval: null,
};
const READY = {
  account_name: "corretora.teste",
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
const WAITS = {
  ...READY,
  refusal: "insurer_approval_missing",
  insured: INSURED,
};
const APPROVED = {
  ...READY,
  insured: { ...INSURED, approval: APPROVAL },
};
let stored: Record<string, unknown>;
let recorded: unknown[];
let published: number;

const button = (name: string): HTMLElement =>
  screen.getByRole("button", { name });

const file = (type: string): File =>
  new File(["conteúdo"], "email.pdf", { type });

function attach(chosen: File): void {
  fireEvent.change(screen.getByLabelText(COPY.proof.label, { exact: false }), {
    target: { files: [chosen] },
  });
}

function show(company = CREATED): void {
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
        <DeploymentProvider personal={false} company={company}>
          <CarouselInstagramBlock
            projectId="p-1"
            unsaved={false}
            cover="/capa.jpg"
            caption="O começo da legenda"
          />
        </DeploymentProvider>
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
}

beforeEach(() => {
  stored = READY;
  recorded = [];
  published = 0;
  server.use(
    http.get(URL, () => HttpResponse.json(stored)),
    http.post(URL, () => {
      published += 1;
      stored = { ...stored, state: "publishing" };
      return HttpResponse.json(stored, { status: 202 });
    }),
    http.post(`${URL}/insurer-approval`, async ({ request }) => {
      const form = await request.formData();
      recorded.push([
        form.get("content"),
        form.get("approved_on"),
        form.has("proof"),
      ]);
      stored = APPROVED;
      return HttpResponse.json(stored, { status: 201 });
    }),
    http.delete(`${URL}/insurer-approval`, () => {
      stored = WAITS;
      return HttpResponse.json(stored);
    }),
  );
});

describe("before a carousel becomes public", () => {
  // Scenario: Ask before it becomes public
  it.each([
    [null, COPY.carousel.now],
    ["failed", COPY.carousel.again],
  ])("asks with what goes out, state %s", async (state, name) => {
    stored = { ...READY, state };
    show();
    await userEvent.click(await screen.findByRole("button", { name }));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText("Publicar em @corretora.teste?")).toBeVisible();
    expect(dialog.getByAltText(COPY.confirm.cover)).toHaveAttribute(
      "src",
      "/capa.jpg",
    );
    expect(dialog.getByText("O começo da legenda")).toBeVisible();
    expect(dialog.getByText(COPY.confirm.consequence)).toBeVisible();
    await userEvent.click(button(COPY.confirm.no));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(published).toBe(0);
    await userEvent.click(button(name));
    await userEvent.click(button(COPY.confirm.yes));
    expect(await screen.findByText(COPY.carousel.publishing)).toBeVisible();
    expect(published).toBe(1);
  });
});

describe("the carousel of an insurance company", () => {
  // Scenario: The texts that are refused
  it("lists the refused texts with their places", async () => {
    const text = { code: "claim_promise", slide: null, language: null };
    stored = {
      ...WAITS,
      refusal: "company_claims_refused",
      insured: {
        ...INSURED,
        refused: [
          {
            ...text,
            slide: 3,
            language: "pt",
            field: null,
            words: "garantido",
          },
          { ...text, slide: 4, language: "en", field: null, words: "always" },
          { ...text, field: "caption", words: "cobertura total" },
          { ...text, field: "other", words: "sem burocracia" },
        ],
      },
    };
    show();
    const list = within(
      await screen.findByRole("list", { name: COPY.refused.label }),
    );
    const places = list
      .getAllByRole("listitem")
      .map(({ textContent }) => textContent);
    expect(places).toEqual([
      "Slide 3, em portuguêsgarantido",
      "Slide 4, em inglêsalways",
      "Legendacobertura total",
      "Textosem burocracia",
    ]);
    expect(screen.queryByText(COPY.approval.title)).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  // Scenario: Record the insurer's approval
  it("records the approval of what it showed", async () => {
    stored = { ...WAITS, automatic: true };
    show();
    expect(
      await screen.findByText(COPY.problems.insurer_approval_missing),
    ).toBeVisible();
    expect(screen.getByText(COPY.approval.covers)).toBeVisible();
    expect(screen.getByText(COPY.approval.publishes)).toBeVisible();
    expect(button(COPY.approval.record)).toBeDisabled();
    fireEvent.change(screen.getByLabelText(COPY.approval.day), {
      target: { value: "2027-01-02" },
    });
    await userEvent.click(
      screen.getByRole("checkbox", {
        name: /Pessoa de Teste \(Compliance, Seguradora de Teste\)/,
      }),
    );
    expect(button(COPY.approval.record)).toBeDisabled();
    attach(file("application/pdf"));
    expect(screen.getByText("email.pdf")).toBeVisible();
    await userEvent.click(button(COPY.approval.record));
    expect(
      await screen.findByText(
        "Aprovado por Pessoa de Teste (Compliance, Seguradora de Teste) em 2 de janeiro de 2027.",
      ),
    ).toBeVisible();
    expect(recorded).toEqual([["hash-1", "2027-01-02", true]]);
    expect(
      screen.getByRole("link", { name: "Baixar o comprovante: email.pdf" }),
    ).toHaveAttribute(
      "href",
      "/api/carousels/p-1/company-instagram/insurer-approval/a-1/proof",
    );
    expect(button(COPY.carousel.now)).toBeEnabled();
  });

  // Scenario: The proof of the approval
  // Scenario: A file that cannot be the proof
  it("says what is taken, and refuses another file", async () => {
    stored = WAITS;
    show();
    expect(await screen.findByText(COPY.proof.accepts)).toBeVisible();
    expect(screen.getByText(COPY.proof.privacy)).toBeVisible();
    attach(file("application/pdf"));
    attach(file("text/html"));
    expect(screen.getByRole("alert")).toHaveTextContent(
      COPY.problems.insurer_proof_of_another_kind,
    );
    expect(screen.queryByText("email.pdf")).toBeNull();
    const large = file("image/jpeg");
    Object.defineProperty(large, "size", { value: 5 * 1024 * 1024 + 1 });
    attach(large);
    expect(screen.getByRole("alert")).toHaveTextContent(
      COPY.problems.insurer_proof_too_large,
    );
    attach(file("image/jpeg"));
    expect(screen.queryByRole("alert")).toBeNull();
  });

  // Scenario: The approval does not count any more
  it("says why an approval is refused, and takes one back", async () => {
    stored = {
      ...APPROVED,
      refusal: "insurer_approval_outdated",
      insured: { ...INSURED, approval: { ...APPROVAL, current: false } },
    };
    const code = "insurer_approval_of_other_content";
    server.use(
      http.post(
        `${URL}/insurer-approval`,
        () => HttpResponse.json({ detail: code, code }, { status: 409 }),
        { once: true },
      ),
    );
    show();
    expect(
      await screen.findByText(COPY.problems.insurer_approval_outdated),
    ).toBeVisible();
    fireEvent.change(screen.getByLabelText(COPY.approval.day), {
      target: { value: "2027-01-02" },
    });
    attach(file("image/png"));
    await userEvent.click(screen.getByRole("checkbox"));
    await userEvent.click(button(COPY.approval.record));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      COPY.problems[code],
    );
    await userEvent.click(screen.getByRole("checkbox"));
    await userEvent.click(button(COPY.approval.record));
    await userEvent.click(
      await screen.findByRole("button", { name: COPY.approval.withdraw }),
    );
    expect(
      await screen.findByText(COPY.problems.insurer_approval_missing),
    ).toBeVisible();
  });

  // Scenario: Facts are missing
  it("names what is missing and leads to the settings", async () => {
    stored = {
      ...READY,
      refusal: "company_insurance_facts_missing",
      missing: ["registration", "approver_role"],
    };
    show();
    expect(await screen.findByText(COPY.facts.registration)).toBeVisible();
    expect(screen.getByText(COPY.facts.approver_role)).toBeVisible();
    expect(screen.queryByText(COPY.facts.insurer)).toBeNull();
    expect(
      screen.getByRole("link", { name: COPY.carousel.studio }),
    ).toHaveAttribute("href", "/dashboard/studio");
  });

  // Scenario: Facts are missing
  it("has no settings to lead to for a listed company", async () => {
    stored = {
      ...READY,
      refusal: "company_insurance_facts_missing",
      missing: ["standard_texts"],
    };
    show("seguros-teste");
    expect(await screen.findByText(COPY.facts.standard_texts)).toBeVisible();
    expect(screen.queryByRole("link")).toBeNull();
  });

  // Scenario: The question is asked again
  it("leads to the question that is asked again", async () => {
    stored = { ...READY, refusal: "company_insurance_ask_again" };
    show();
    expect(
      await screen.findByRole("link", { name: COPY.carousel.studio }),
    ).toHaveAttribute("href", "/dashboard/studio?insurance=again");
  });
});
