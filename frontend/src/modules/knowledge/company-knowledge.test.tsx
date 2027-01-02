/** Gherkin: tests/features/company-knowledge-ae0817.feature, company-instagram-ae0818.feature */
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import KnowledgePage from "@/app/dashboard/knowledge/page";
import { DeploymentProvider } from "@/components/providers";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { server } from "@/test/mocks/server";

vi.unmock("next-intl");

const COPY = pt.knowledge.company;
const LIST = "*/api/business-profile/documents";
const LIMITS = { documents: 2, megabytes: 1, pages: 200 };
const MANUAL = {
  id: "d-1",
  title: "Manual da loja",
  kind: "pdf",
  pages: 12,
  characters: 900,
  state: "ready",
  created_at: "2027-01-01T10:00:00Z",
};
const NOTE = {
  ...MANUAL,
  id: "d-2",
  title: "Perguntas",
  kind: "txt",
  pages: null,
};
let stored: (typeof MANUAL | typeof NOTE)[];
let sent: string[];
let answer: () => Response | Promise<Response>;

const filled = (
  text: string,
  values: Record<string, string | number>,
): string =>
  Object.entries(values).reduce(
    (said, [key, value]) => said.replace(`{${key}}`, String(value)),
    text,
  );
const button = (name: string): HTMLElement =>
  screen.getByRole("button", { name });
const removeButton = (title: string): HTMLElement =>
  button(filled(pt.knowledge.document.delete, { title }));

function show(
  company: string | null = "c-1",
  locale: "pt" | "en" = "pt",
): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <NextIntlClientProvider
      locale={locale}
      messages={locale === "pt" ? pt : en}
    >
      <QueryClientProvider client={client}>
        <DeploymentProvider personal={company === null} company={company}>
          <KnowledgePage />
        </DeploymentProvider>
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
}

function pick(file: File): void {
  fireEvent.change(screen.getByLabelText(pt.knowledge.upload.selectFile), {
    target: { files: [file] },
  });
}

const textFile = (name = "regras.txt", content = "Troca em 7 dias"): File =>
  new File([content], name, { type: "text/plain" });

beforeEach(() => {
  stored = [MANUAL, NOTE];
  sent = [];
  answer = () => {
    const made = { ...NOTE, id: "d-3", title: "Regras de troca" };
    stored = [made, ...stored];
    return HttpResponse.json(made, { status: 201 });
  };
  server.use(
    http.get(LIST, () =>
      HttpResponse.json({
        items: stored,
        total: stored.length,
        limits: LIMITS,
      }),
    ),
    http.post(LIST, async ({ request }) => {
      sent.push(await request.text());
      return answer();
    }),
    http.delete(`${LIST}/:id`, ({ params }) => {
      const there = stored.some((each) => each.id === params.id);
      stored = stored.filter((each) => each.id !== params.id);
      return new HttpResponse(null, { status: there ? 204 : 404 });
    }),
  );
});

describe("the documents of a company", () => {
  // Scenario: The wording about documents
  it.each([
    ["pt", pt, /nomes, CPF, dados de saúde/],
    ["en", en, /names, CPF numbers, health data/],
  ] as const)(
    "says what leaves the studio in %s",
    async (locale, texts, asks) => {
      show("c-1", locale);
      expect(
        await screen.findByText(texts.knowledge.company.sentToAi),
      ).toBeVisible();
      expect(screen.getByText(asks)).toBeVisible();
    },
  );

  // Scenario: The page of a company
  it("lists them and says what they are for", async () => {
    show();
    expect(
      await screen.findByRole("heading", { name: MANUAL.title }),
    ).toBeVisible();
    expect(screen.getByText(/^PDF · 12 páginas · /)).toBeVisible();
    expect(screen.getByText(/^TXT · \d/)).toBeVisible();
    expect(screen.getAllByText(COPY.ready)).toHaveLength(2);
    for (const text of [COPY.about, COPY.private, COPY.notOfficial]) {
      expect(screen.getByText(text)).toBeVisible();
    }
    expect(screen.getByText("2 de 2")).toBeVisible();
  });

  it("speaks English too", async () => {
    show("c-1", "en");
    expect(await screen.findByText(/^PDF · 12 pages · /)).toBeVisible();
    expect(screen.getByText(en.knowledge.company.about)).toBeVisible();
  });

  // Scenario: All the documents it may have
  it("takes no other when it is full", async () => {
    show();
    expect(
      await screen.findByText(filled(COPY.full, { count: 2 })),
    ).toBeVisible();
    expect(screen.queryByLabelText(pt.knowledge.upload.selectFile)).toBeNull();
  });

  // Scenario: No documents yet
  it("says what to send first", async () => {
    stored = [];
    show();
    expect(
      await screen.findByRole("heading", { name: COPY.emptyTitle }),
    ).toBeVisible();
    expect(screen.getByText(COPY.emptyHint)).toBeVisible();
    expect(
      screen.getByText(filled(COPY.supports, { megabytes: 1, pages: 200 })),
    ).toBeVisible();
  });

  // Scenario: A document is sent
  it("sends one, says that it is read and then lists it", async () => {
    stored = [MANUAL];
    let finish: (() => void) | undefined;
    const reading = new Promise<void>((resolve) => {
      finish = resolve;
    });
    const made = answer;
    answer = async () => {
      await reading;
      return made();
    };
    show();
    await screen.findByRole("heading", { name: MANUAL.title });
    pick(textFile());
    const name = screen.getByLabelText(COPY.name);
    expect(name).toHaveValue("regras");
    await userEvent.clear(name);
    await userEvent.type(name, "Regras de troca");
    await userEvent.click(button(COPY.send));
    expect(await screen.findByText(COPY.reading)).toBeVisible();
    finish?.();
    expect(
      await screen.findByRole("heading", { name: "Regras de troca" }),
    ).toBeVisible();
    expect(
      screen.getByText(filled(COPY.sent, { name: "Regras de troca" })),
    ).toBeVisible();
    expect(screen.queryByText(COPY.reading)).toBeNull();
    expect(sent).toHaveLength(1);
    expect(sent[0]).toContain("Regras de troca");
  });

  // Scenario: A file that is refused
  it.each([
    [409, "company_document_limit_reached", "full"],
    [413, "company_document_too_large", "tooLarge"],
    [413, "", "tooLarge"],
    [415, "company_document_kind_not_accepted", "kind"],
    [422, "company_document_too_long", "tooLong"],
    [422, "company_document_unreadable", "unreadable"],
    [422, "company_document_without_text", "noText"],
    [409, "only_a_company_has_these_rubrics", "otherStudio"],
    [429, "", "tooOften"],
    [500, "", "unknown"],
  ] as const)("says why for %i %s", async (status, code, key) => {
    stored = [];
    answer = () => HttpResponse.json({ detail: code, code }, { status });
    show();
    await screen.findByRole("heading", { name: COPY.emptyTitle });
    pick(textFile());
    await userEvent.click(button(COPY.send));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      filled(COPY.refused[key], { documents: 2, megabytes: 1, pages: 200 }),
    );
    expect(screen.getByLabelText(COPY.name)).toHaveValue("regras");
    await userEvent.click(button(pt.knowledge.document.removeFile));
    expect(screen.queryByRole("alert")).toBeNull();
  });

  // Scenario: A file that cannot be sent
  it.each([
    [
      new File(["x"], "foto.png", { type: "image/png" }),
      pt.knowledge.upload.error.fileType,
    ],
    [
      textFile("grande.txt", "x".repeat(1024 * 1024 + 1)),
      filled(COPY.refused.tooLarge, { megabytes: 1 }),
    ],
  ])("says so before it is sent", async (file, said) => {
    stored = [];
    show();
    await screen.findByRole("heading", { name: COPY.emptyTitle });
    pick(file);
    expect(screen.getByRole("alert")).toHaveTextContent(said);
    expect(button(COPY.send)).toBeDisabled();
  });

  // Scenario: A document is removed
  it("asks before one is removed", async () => {
    show();
    await screen.findByRole("heading", { name: MANUAL.title });
    await userEvent.click(removeButton(MANUAL.title));
    expect(
      screen.getByText(filled(COPY.remove.body, { name: MANUAL.title })),
    ).toBeVisible();
    await userEvent.click(button(COPY.remove.cancel));
    expect(stored).toHaveLength(2);
    await userEvent.click(removeButton(MANUAL.title));
    await userEvent.click(button(COPY.remove.confirm));
    await waitFor(() =>
      expect(screen.queryByRole("heading", { name: MANUAL.title })).toBeNull(),
    );
    expect(stored).toEqual([NOTE]);
  });

  it("counts one that is gone already as removed, and tells a failure", async () => {
    show();
    await screen.findByRole("heading", { name: MANUAL.title });
    stored = [NOTE];
    await userEvent.click(removeButton(MANUAL.title));
    await userEvent.click(button(COPY.remove.confirm));
    await waitFor(() =>
      expect(screen.queryByRole("heading", { name: MANUAL.title })).toBeNull(),
    );
    server.use(
      http.delete(`${LIST}/:id`, () => new HttpResponse(null, { status: 500 })),
    );
    await userEvent.click(removeButton(NOTE.title));
    await userEvent.click(button(COPY.remove.confirm));
    expect(await screen.findByText(COPY.remove.error)).toBeVisible();
  });

  it("can be loaded again after a failure", async () => {
    server.use(
      http.get(LIST, () => new HttpResponse(null, { status: 500 }), {
        once: true,
      }),
    );
    show();
    expect(await screen.findByText(COPY.failed)).toBeVisible();
    await userEvent.click(button(COPY.retry));
    expect(
      await screen.findByRole("heading", { name: MANUAL.title }),
    ).toBeVisible();
  });

  // Scenario: The personal page stays as it is
  it("is not the page of the owner", async () => {
    const asked: string[] = [];
    server.use(
      http.get("*/api/*", ({ request }) => {
        asked.push(new URL(request.url).pathname);
        return HttpResponse.json({ items: [], total: 0, limit: 50, offset: 0 });
      }),
    );
    show(null);
    expect(await screen.findByText(pt.knowledge.empty.title)).toBeVisible();
    expect(screen.getByText(pt.knowledge.description)).toBeVisible();
    expect(screen.queryByText(COPY.about)).toBeNull();
    expect(asked).toEqual(["/api/documents"]);
  });
});
