/** Gherkin: tests/features/create-design-family-ae0792.feature */
import { existsSync } from "node:fs";
import { join } from "node:path";
import { NextIntlClientProvider } from "next-intl";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PersonalCreate } from "@/app/dashboard/create/personal-create";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import {
  DEFAULT_IMAGE_PRESET,
  PHOTO_EDITORIAL_PRESET,
  POV_EDITORIAL_PRESET,
} from "@/constants/create";
import { SLIDE_DESIGNS } from "@/constants/slide-designs";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { ApiError } from "@/lib/api-client";
import { carouselCreateRequestSchema } from "@/schemas/carousel";
import { buildCarouselCreateRequest } from "./helpers";
import { INITIAL_CREATE_FORM_STATE } from "./types";

const m = vi.hoisted(() => ({
  create: vi.fn<(body: Record<string, unknown>) => Promise<unknown>>(),
}));

const POSTER = "cartaz_de_feira";
const HAND_PICKED_PRESET = "openai__cinematic";
const COPY = en.create.design;

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/dashboard/create",
}));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall: (url: string, _schema: unknown, init?: RequestInit) =>
    answer(url, init),
}));

function answer(url: string, init?: RequestInit): Promise<unknown> {
  if (init?.method === HTTP_METHODS.POST && url === API_ENDPOINTS.CAROUSELS) {
    return m.create(JSON.parse(init.body as string) as Record<string, unknown>);
  }
  return Promise.reject(new ApiError(404, "not part of this test"));
}

type User = ReturnType<typeof userEvent.setup>;

function renderForm(): User {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  render(
    <NextIntlClientProvider locale="en" messages={en}>
      <QueryClientProvider client={client}>
        <PersonalCreate />
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
  return userEvent.setup();
}

const design = (name: string): HTMLElement =>
  within(screen.getByRole("radiogroup", { name: /Slide design/ })).getByRole(
    "radio",
    { name: new RegExp(`^${name}`) },
  );
const studio = (): HTMLElement => design(COPY.options.studio.name);
const poster = (): HTMLElement => design(COPY.options.cartaz_de_feira.name);
const preset = (): HTMLElement =>
  screen.getByLabelText(en.create.form.imagePresetLabel);
const mode = (desc: string): HTMLElement =>
  screen.getByRole("radio", { name: new RegExp(desc) });
const templateSection = (): HTMLElement | null =>
  screen.queryByRole("radiogroup", {
    name: new RegExp(en.create.form.sectionTemplate),
  });
const field = (label: string): HTMLElement =>
  screen.getByRole("textbox", { name: (name) => name.startsWith(label) });

async function created(user: User): Promise<Record<string, unknown>> {
  await user.type(field(en.create.form.topicLabel), "Oranges");
  await user.type(field(en.create.form.audienceLabel), "Shoppers");
  await user.click(
    screen.getByRole("button", { name: en.create.form.startCarousel }),
  );
  await waitFor(() => expect(m.create).toHaveBeenCalledOnce());
  return m.create.mock.calls[0]![0];
}

beforeEach(() => {
  m.create.mockReset();
  m.create.mockRejectedValue(new ApiError(500, "stop here"));
});

describe("The design of a new carousel", () => {
  // Scenario: The designs on a phone
  it("describes only the chosen design on a phone, by keyboard too", async () => {
    const user = renderForm();
    const words = screen.getByText(COPY.options.cartaz_de_feira.desc);
    expect(words).toHaveClass("max-sm:sr-only");
    poster().focus();
    await user.keyboard("{Enter}");
    expect(poster()).toBeChecked();
    expect(words).not.toHaveClass("max-sm:sr-only");
    expect(screen.getByText(COPY.options.studio.desc)).toHaveClass(
      "max-sm:sr-only",
    );
  });

  // Scenario: The studio design is chosen until another one is
  it("starts with the studio design and names none", async () => {
    const user = renderForm();
    expect(studio()).toBeChecked();
    expect(poster()).not.toBeChecked();
    expect(await created(user)).not.toHaveProperty("visual_template");
  });

  // Scenario: The chosen design goes with the carousel
  it("names the chosen design in the request", async () => {
    const user = renderForm();
    await user.click(poster());
    expect(poster()).toBeChecked();
    expect(await created(user)).toMatchObject({
      visual_template: POSTER,
      image_style: "photo_editorial",
    });
  });

  // Scenario: A design family asks for photographs
  it("switches to photographs and leaves the preset free", async () => {
    const user = renderForm();
    await user.click(poster());
    expect(preset()).toHaveValue(PHOTO_EDITORIAL_PRESET);
    await user.selectOptions(preset(), HAND_PICKED_PRESET);
    await user.click(poster());
    expect(preset()).toHaveValue(HAND_PICKED_PRESET);
  });

  // Scenario: Going back to the studio design
  it("goes back to the usual preset, not over a hand-picked one", async () => {
    const user = renderForm();
    await user.click(poster());
    await user.click(studio());
    expect(preset()).toHaveValue(DEFAULT_IMAGE_PRESET);
    await user.click(poster());
    await user.selectOptions(preset(), HAND_PICKED_PRESET);
    await user.click(studio());
    expect(preset()).toHaveValue(HAND_PICKED_PRESET);
    expect(await created(user)).not.toHaveProperty("visual_template");
  });

  // Scenario: A design family says what it leaves aside
  it("hides the Radar template and explains the colours", async () => {
    const user = renderForm();
    expect(templateSection()).toBeInTheDocument();
    expect(screen.queryByText(COPY.ownColours)).not.toBeInTheDocument();
    await user.click(poster());
    expect(templateSection()).not.toBeInTheDocument();
    expect(screen.getByText(COPY.ownColours)).toBeInTheDocument();
  });

  // Scenario: The formats of a point of view stay
  // Scenario: Changing the mode keeps the photographs of a design family
  it("keeps the formats and the photographs in a point of view", async () => {
    const user = renderForm();
    await user.click(poster());
    await user.click(mode(en.create.mode.pov.desc));
    expect(templateSection()).toBeInTheDocument();
    expect(preset()).toHaveValue(PHOTO_EDITORIAL_PRESET);
    await user.click(studio());
    expect(preset()).toHaveValue(POV_EDITORIAL_PRESET);
  });
});

describe("The catalogue of designs", () => {
  // Scenario: Each design shows a picture of its slides
  it.each(SLIDE_DESIGNS)("has texts and a picture: $labelKey", (option) => {
    const key = option.labelKey as keyof typeof COPY.options;
    for (const copy of [en, pt]) {
      expect(copy.create.design.options[key].name).not.toBe("");
      expect(copy.create.design.options[key].desc).not.toBe("");
    }
    expect(existsSync(join(process.cwd(), "public", option.preview))).toBe(
      true,
    );
  });

  // Scenario: An unknown design is refused before it is sent
  it("refuses a design the studio does not have", () => {
    const request = {
      ...buildCarouselCreateRequest({
        ...INITIAL_CREATE_FORM_STATE,
        topic: "Oranges",
        audience: "Shoppers",
      }),
      visual_template: "etiqueta",
    };
    expect(carouselCreateRequestSchema.safeParse(request).success).toBe(false);
  });
});
