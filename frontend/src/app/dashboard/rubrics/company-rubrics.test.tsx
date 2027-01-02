/** Gherkin: tests/features/company-rubrics-ae0816.feature */
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import pt from "@/i18n/locales/pt.json";
import { server } from "@/test/mocks/server";
import RubricsPage from "./page";

vi.unmock("next-intl");

const COPY = pt.rubrics.company;
const FORM = pt.rubrics.form;
const PANEL = pt.rubrics.panel;
const LIST = "*/api/business-profile/rubrics";
const ONE = `${LIST}/:id`;
const CRITERION = {
  id: "c1",
  name: "Clareza",
  description: "Dá para entender na primeira leitura?",
  weight: 0.4,
  evaluation_method: "ai_auto",
  min_threshold: 0.7,
  scoring_scale: "0-100",
  prompt_template: "Alto quando a frase é direta.",
};
const OWN = {
  id: "own-1",
  name: "Textos curtos",
  description: null,
  criteria: [CRITERION],
  applicable_content_types: ["carousel"],
  is_default: false,
  created_at: "2027-01-01T10:00:00Z",
  updated_at: "2027-01-01T10:00:00Z",
  version: 1,
};
const STUDIO = {
  ...OWN,
  id: "studio",
  name: "studio c-1234",
  is_default: true,
  created_at: "2027-01-01T12:00:00Z",
};
let stored: (typeof OWN)[];
let sent: { method: string; id?: string; body?: Record<string, unknown> }[];

const press = (name: string): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const label = (text: string, name: string): string =>
  text.replace("{name}", name);
const refuse = (status: number, code: string): Response =>
  HttpResponse.json({ detail: code, code }, { status });

async function open(): Promise<void> {
  render(
    <NextIntlClientProvider locale="pt" messages={pt}>
      <DeploymentProvider personal={false} company="c-1234">
        <RubricsPage />
      </DeploymentProvider>
    </NextIntlClientProvider>,
  );
  await screen.findByRole("heading", { name: COPY.studioName });
}

beforeEach(() => {
  stored = [OWN, STUDIO];
  sent = [];
  server.use(
    http.get(LIST, () =>
      HttpResponse.json({ items: stored, total: stored.length }),
    ),
    http.post(LIST, async ({ request }) => {
      const body = (await request.json()) as typeof OWN;
      sent.push({ method: "POST", body });
      return HttpResponse.json({ ...OWN, ...body, id: "new" }, { status: 201 });
    }),
    http.put(ONE, async ({ request, params }) => {
      const body = (await request.json()) as typeof OWN;
      sent.push({ method: "PUT", id: String(params.id), body });
      return HttpResponse.json({ ...OWN, ...body, id: "own-2" });
    }),
    http.delete(ONE, ({ params }) => {
      sent.push({ method: "DELETE", id: String(params.id) });
      return new HttpResponse(null, { status: 204 });
    }),
  );
});

describe("the rubrics of a company", () => {
  // Scenario: The page of a company
  it("shows the studio's rubric first, which cannot be changed", async () => {
    await open();
    const names = screen
      .getAllByRole("heading", { level: 3 })
      .map((each) => each.textContent);
    expect(names).toEqual([COPY.studioName, OWN.name]);
    expect(screen.getByText(PANEL.default)).toBeVisible();
    for (const action of [PANEL.editLabel, PANEL.deleteLabel]) {
      expect(
        screen.queryByRole("button", { name: label(action, COPY.studioName) }),
      ).toBeNull();
      expect(
        screen.getByRole("button", { name: label(action, OWN.name) }),
      ).toBeVisible();
    }
    expect(screen.queryByText(STUDIO.name)).toBeNull();
  });

  // Scenario: The page of a company
  it("says that the locked rules are not part of a rubric", async () => {
    await open();
    expect(screen.getByRole("note")).toHaveTextContent(COPY.rules);
    await press(pt.rubrics.page.new);
    expect(screen.getByRole("note")).toHaveTextContent(COPY.rules);
  });

  // Scenario: A rubric in plain words
  it("asks only for what a company decides", async () => {
    await open();
    await press(pt.rubrics.page.new);
    await userEvent.type(screen.getByLabelText(FORM.name), "Nossa régua");
    await press(FORM.addCriterion);
    await userEvent.type(screen.getByLabelText(FORM.criterionName), "Tom");
    expect(screen.getByLabelText(COPY.weight)).toBeVisible();
    expect(screen.getByLabelText(COPY.minThreshold)).toBeVisible();
    expect(screen.getByLabelText(COPY.promptTemplate)).toBeVisible();
    expect(screen.queryByText(FORM.contentTypes)).toBeNull();
    expect(screen.queryByLabelText(FORM.evaluationMethod)).toBeNull();
    expect(screen.queryByLabelText(FORM.scoringScale)).toBeNull();
    await press(FORM.create);
    await screen.findByRole("heading", { name: "Nossa régua" });
    expect(sent).toHaveLength(1);
    expect(sent[0]?.body).toMatchObject({
      name: "Nossa régua",
      criteria: [{ name: "Tom", weight: 0.5, min_threshold: 0.7 }],
    });
  });

  // Scenario: A copy
  it.each([COPY.studioName, OWN.name])("copies %s", async (name) => {
    await open();
    await press(label(PANEL.copyLabel, name));
    expect(screen.getByLabelText(FORM.name)).toHaveValue(
      label(COPY.copyName, name),
    );
    expect(screen.getByLabelText(FORM.criterionName)).toHaveValue("Clareza");
    await press(FORM.create);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0]?.method).toBe("POST");
  });

  // Scenario: A change says what it touches
  it("says that earlier carousels keep their criteria", async () => {
    await open();
    await press(label(PANEL.editLabel, OWN.name));
    expect(screen.getByRole("note")).toHaveTextContent(COPY.earlier);
    await press(FORM.save);
    await screen.findByRole("heading", { name: COPY.studioName });
    expect(sent[0]).toMatchObject({ method: "PUT", id: OWN.id });

    await press(label(PANEL.deleteLabel, OWN.name));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent(label(COPY.delete.body, OWN.name));
    await userEvent.click(
      within(dialog).getByRole("button", { name: COPY.delete.confirm }),
    );
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(sent[1]).toEqual({ method: "DELETE", id: "own-2" });
    expect(screen.queryByRole("heading", { name: OWN.name })).toBeNull();
  });

  // Scenario: Somebody else removed it
  it("keeps what was written and stores it as a new rubric", async () => {
    await open();
    await press(label(PANEL.editLabel, OWN.name));
    await userEvent.type(screen.getByLabelText(FORM.name), " e claros");
    stored = [STUDIO];
    server.use(http.put(ONE, () => refuse(404, "rubric_not_found")));
    await press(FORM.save);
    expect(await screen.findByText(COPY.refused.gone)).toBeVisible();
    expect(screen.getByLabelText(FORM.name)).toHaveValue(
      "Textos curtos e claros",
    );
    await press(FORM.save);
    await screen.findByRole("heading", { name: "Textos curtos e claros" });
    expect(sent).toMatchObject([{ method: "POST" }]);
    expect(screen.queryByRole("heading", { name: OWN.name })).toBeNull();
  });

  // Scenario: Somebody else removed it
  it("takes a rubric off the list that was removed elsewhere", async () => {
    await open();
    stored = [STUDIO];
    server.use(http.delete(ONE, () => refuse(404, "rubric_not_found")));
    await press(label(PANEL.deleteLabel, OWN.name));
    await press(COPY.delete.confirm);
    await waitFor(() =>
      expect(screen.queryByRole("heading", { name: OWN.name })).toBeNull(),
    );
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  // Scenario: Limits in the form
  it.each([
    [409, "company_rubric_limit_reached", COPY.refused.limit],
    [409, "only_a_company_has_these_rubrics", COPY.refused.otherStudio],
    [429, "Rate limit exceeded", COPY.refused.tooOften],
    [500, "secret text of the server", FORM.errors.save],
  ])("says a refusal in words: %s %s", async (status, code, words) => {
    await open();
    server.use(http.post(LIST, () => refuse(status, code)));
    await press(label(PANEL.copyLabel, OWN.name));
    await press(FORM.create);
    expect(await screen.findByText(words)).toBeVisible();
    expect(screen.queryByText(code)).toBeNull();
  });

  it("says so when a rubric cannot be deleted", async () => {
    await open();
    server.use(http.delete(ONE, () => refuse(500, "boom")));
    await press(label(PANEL.deleteLabel, OWN.name));
    await press(COPY.delete.confirm);
    expect(await screen.findByText(COPY.delete.error)).toBeVisible();
  });

  // Scenario: Limits in the form
  it("stops texts that are too long and a thirteenth criterion", async () => {
    stored = [
      {
        ...OWN,
        criteria: Array.from({ length: 12 }, (_none, at) => ({
          ...CRITERION,
          id: `c${at}`,
          name: at === 0 ? "x".repeat(201) : CRITERION.name,
          description: at === 0 ? "x".repeat(1001) : "",
        })),
      },
      STUDIO,
    ];
    await open();
    await press(label(PANEL.editLabel, OWN.name));
    expect(
      screen.queryByRole("button", { name: FORM.addCriterion }),
    ).toBeNull();
    expect(screen.getByText(FORM.errors.criteriaLimit)).toBeVisible();
    await press(FORM.save);
    expect(screen.getByText(FORM.errors.criterionNameLimit)).toBeVisible();
    expect(screen.getByText(FORM.errors.textLimit)).toBeVisible();
    expect(sent).toEqual([]);
  });
});

// Scenario: The personal page stays as it is
it("keeps the owner's page, its fields and its requests", async () => {
  const asked: string[] = [];
  server.use(
    http.get("*/api/rubrics", ({ request }) => {
      asked.push(new URL(request.url).pathname);
      return HttpResponse.json({ items: [STUDIO], total: 1 });
    }),
  );
  render(
    <NextIntlClientProvider locale="pt" messages={pt}>
      <DeploymentProvider personal>
        <RubricsPage />
      </DeploymentProvider>
    </NextIntlClientProvider>,
  );
  await screen.findByRole("heading", { name: STUDIO.name });
  expect(asked).toEqual(["/api/rubrics"]);
  expect(screen.queryByRole("note")).toBeNull();
  expect(
    screen.queryByRole("button", { name: label(PANEL.copyLabel, STUDIO.name) }),
  ).toBeNull();
  await press(label(PANEL.editLabel, STUDIO.name));
  expect(screen.getByText(FORM.contentTypes)).toBeVisible();
  expect(screen.getByLabelText(FORM.evaluationMethod)).toBeVisible();
  expect(screen.getByLabelText(FORM.scoringScale)).toBeVisible();
  expect(screen.getByLabelText(FORM.promptTemplate)).toBeVisible();
  expect(screen.queryByRole("note")).toBeNull();
});
