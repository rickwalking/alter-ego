/** Gherkin: tests/features/insurance-publishing-ae0819.feature */
import { beforeEach, describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import { ApiError } from "@/lib/api-client";
import { fireEvent, render, screen } from "@/test/utils";
import { ASK_AGAIN, EMPTY_ANSWERS, NO_INSURANCE } from "./constants";
import { StudioSettingsPage } from "./index";
import { sentBody } from "./test-data";

const { apiCall } = vi.hoisted(() => ({
  apiCall:
    vi.fn<
      (url: string, schema: unknown, init?: RequestInit) => Promise<unknown>
    >(),
}));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall,
}));

const T = en.studioCompanies.insurance;
const SETTINGS = en.studioCompanies.settings;
const ANSWERS = {
  ...EMPTY_ANSWERS,
  name: "Bia Corretora",
  about: "proteção para a família",
  audience: "quem tem filhos",
};

const radio = (name: string): HTMLElement =>
  screen.getByRole("radio", { name });
const saves = (): readonly unknown[][] =>
  apiCall.mock.calls.filter(([, , init]) => init);

function answers(
  insurance: object | null,
  save = (): Promise<unknown> => Promise.resolve(ANSWERS),
): void {
  apiCall.mockImplementation((_url, _schema, init) =>
    init ? save() : Promise.resolve({ ...ANSWERS, insurance }),
  );
}

function save(): void {
  fireEvent.click(screen.getByRole("button", { name: SETTINGS.save }));
}

beforeEach(() => apiCall.mockReset());

describe("the question about insurance", () => {
  // Scenario: The question about insurance
  it("has nothing chosen, and a yes asks for the facts", async () => {
    answers(null);
    render(<StudioSettingsPage />);
    expect(await screen.findByText(T.question)).toBeVisible();
    expect(radio(T.yes)).not.toBeChecked();
    expect(radio(T.no)).not.toBeChecked();
    expect(radio(T.no)).toBeRequired();
    expect(screen.queryByLabelText(T.facts.insurer)).toBeNull();
    fireEvent.click(radio(T.yes));
    expect(screen.getByText(T.rules)).toBeVisible();
    const registration = screen.getByLabelText(T.facts.registration);
    expect(registration).not.toBeRequired();
    fireEvent.change(registration, { target: { value: "123456" } });
    fireEvent.change(screen.getByLabelText(T.facts.insurer), {
      target: { value: "  " },
    });
    save();
    expect(await screen.findByText(SETTINGS.saved)).toBeVisible();
    expect(sentBody(saves()[0])).toMatchObject({
      insurance: { ...NO_INSURANCE, sells: true, registration: "123456" },
    });
  });

  // Scenario: The question is asked again
  it("asks plainly once more after a no that does not fit", async () => {
    answers(NO_INSURANCE, () =>
      Promise.reject(new ApiError(422, "no", ASK_AGAIN)),
    );
    render(<StudioSettingsPage />);
    expect(await screen.findByText(T.question)).toBeVisible();
    expect(radio(T.no)).toBeChecked();
    save();
    expect(await screen.findByText(T.again)).toBeVisible();
    expect(screen.getByText(SETTINGS.askedAgain)).toBeVisible();
    expect(radio(T.no)).not.toBeChecked();
    answers(NO_INSURANCE);
    fireEvent.click(radio(T.no));
    expect(radio(T.no)).toBeChecked();
    save();
    expect(await screen.findByText(SETTINGS.saved)).toBeVisible();
    expect(sentBody(saves()[1])).toMatchObject({
      name: ANSWERS.name,
      insurance: { sells: false, asked_again: true },
    });
  });

  // Scenario: The question is asked again
  it("asks again whoever comes from a carousel that was refused", async () => {
    answers(NO_INSURANCE);
    render(<StudioSettingsPage asksAgain />);
    expect(await screen.findByText(T.again)).toBeVisible();
    expect(radio(T.no)).not.toBeChecked();
  });
});
