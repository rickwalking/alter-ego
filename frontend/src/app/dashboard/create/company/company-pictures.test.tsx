/** Gherkin: tests/features/company-picture-styles-ae0814.feature */
import type { ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { IMAGE_PRESETS } from "@/constants/create";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { ApiError } from "@/lib/api-client";
import { INSURANCE_PROFILE } from "@/test/company-profile";
import { CompanyCreateForm } from "./company-create-form";
import { COMPANY_PICTURE_STYLES } from "./company-pictures";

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
const STYLES = COPY.pictures.styles;
const UNPROCESSABLE = 422;

const choose = (name: string): Promise<void> =>
  userEvent.click(screen.getByRole("radio", { name: new RegExp(`^${name}`) }));

const pictures = (): HTMLElement =>
  screen.getByRole("group", { name: COPY.pictures.label });

async function create(): Promise<unknown> {
  m.create.mockClear();
  await userEvent.click(screen.getByRole("button", { name: COPY.submit }));
  await waitFor(() => expect(m.create).toHaveBeenCalledOnce());
  return m.create.mock.lastCall?.[0];
}

beforeEach(async () => {
  m.create.mockResolvedValue({ id: "new-id" });
  const client = new QueryClient();
  const wrapper = ({
    children,
  }: Readonly<{ children: ReactNode }>): React.ReactElement => (
    <NextIntlClientProvider locale="pt" messages={pt}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </NextIntlClientProvider>
  );
  render(<CompanyCreateForm profile={INSURANCE_PROFILE} />, { wrapper });
  await userEvent.type(
    screen.getByRole("textbox", { name: COPY.topicLabel }),
    "Carência",
  );
});

describe("the pictures of a company's carousel", () => {
  // Scenario: No pictures until they are chosen
  it("starts without generated pictures", async () => {
    const [first] = within(pictures()).getAllByRole("radio");
    expect(first).toBeChecked();
    expect(first).toHaveAccessibleName(
      new RegExp(`^${COPY.pictures.noneName}`),
    );
    expect(await create()).not.toHaveProperty("pictures");
  });

  // Scenario: Every style a company can use
  it("names every style but the one of the owner's photo", () => {
    expect(COMPANY_PICTURE_STYLES).toHaveLength(IMAGE_PRESETS.length - 1);
    expect(COMPANY_PICTURE_STYLES).not.toContain("pov_editorial");
    expect(within(pictures()).getAllByRole("radio")).toHaveLength(
      IMAGE_PRESETS.length,
    );
    for (const locale of [pt, en]) {
      const texts = locale.companyCreate.pictures.styles;
      expect(new Set(Object.keys(texts))).toEqual(
        new Set(COMPANY_PICTURE_STYLES),
      );
    }
    for (const { name, description } of Object.values(STYLES)) {
      expect(within(pictures()).getByText(name)).toBeVisible();
      expect(within(pictures()).getByText(description)).toBeVisible();
    }
  });

  // Scenario: The chosen style goes with the carousel
  it("asks for generated pictures in the chosen style", async () => {
    await choose(STYLES.cinematic.name);
    expect(await create()).toMatchObject({
      pictures: "generated",
      image_model: "openai",
      image_style: "cinematic",
    });
  });

  // Scenario: A design that draws every slide itself
  it("says why a design of scenes takes none, and keeps the choice", async () => {
    await choose(STYLES.cinematic.name);
    await choose(pt.create.design.options.eco.name);
    expect(
      within(pictures()).getByText(COPY.pictures.drawnWhole),
    ).toBeVisible();
    expect(within(pictures()).queryByRole("radio")).toBeNull();
    const sent = await create();
    expect(sent).not.toHaveProperty("pictures");
    expect(sent).toMatchObject({ image_style: "flat_editorial" });

    await choose(COPY.design.usualName);
    expect(
      screen.getByRole("radio", { name: new RegExp(STYLES.cinematic.name) }),
    ).toBeChecked();
  });

  // Scenario: The server refuses the choice
  it.each([
    ["pictures_not_a_choice_in_this_studio", "picturesNotAChoice"],
    ["design_takes_no_pictures", "designTakesNoPictures"],
  ] as const)("explains the refusal %s", async (code, key) => {
    const refusal = new ApiError(UNPROCESSABLE, "refused");
    refusal.detail = code;
    m.create.mockRejectedValue(refusal);
    await create();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      pt.create.errors[key],
    );
  });
});
