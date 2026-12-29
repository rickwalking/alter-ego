/** Gherkin: tests/features/saved-covers-ae0688.feature */
import { NextIntlClientProvider } from "next-intl";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PersonalCreate } from "@/app/dashboard/create/personal-create";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import en from "@/i18n/locales/en.json";
import { ApiError } from "@/lib/api-client";

const m = vi.hoisted(() => ({
  push: vi.fn<(href: string) => void>(),
  photos: [] as { id: string; created_at: string }[],
  covers: vi.fn<() => Promise<unknown>>(),
  create: vi.fn<(body: Record<string, unknown>) => Promise<unknown>>(),
  generate: vi.fn<(body: Record<string, unknown>) => Promise<unknown>>(),
}));

const PHOTO_ID = "0b7c1d2e-3f4a-4b5c-8d6e-7f8091a2b3c4";
const COVER_ID = "1c8d2e3f-4a5b-4c6d-9e7f-8091a2b3c4d5";
const PROJECT_ID = "new-id";
const COPY = en.create.cover;
const COVER_NAME = "Saved cover 1: Not used yet";

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: m.push }),
  usePathname: () => "/dashboard/create",
}));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall: (url: string, _schema: unknown, init?: RequestInit) =>
    answer(url, init),
}));

function refusal(detail: string): ApiError {
  return Object.assign(new ApiError(422, detail), { detail });
}

function answer(url: string, init?: RequestInit): Promise<unknown> {
  const body = (init?.body ? JSON.parse(init.body as string) : {}) as Record<
    string,
    unknown
  >;
  if (init?.method === HTTP_METHODS.POST) {
    return url === API_ENDPOINTS.CAROUSELS ? m.create(body) : m.generate(body);
  }
  if (url === API_ENDPOINTS.SAVED_COVERS) {
    return m.covers();
  }
  if (url.startsWith(API_ENDPOINTS.CREATOR_ASSETS)) {
    return Promise.resolve({ items: m.photos });
  }
  return Promise.reject(new ApiError(404, "not part of this test"));
}

const field = (label: string): HTMLElement =>
  screen.getByRole("textbox", { name: (name) => name.startsWith(label) });

async function renderPov(): Promise<ReturnType<typeof userEvent.setup>> {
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
  const user = userEvent.setup();
  await user.click(
    screen.getByRole("radio", { name: new RegExp(en.create.mode.pov.desc) }),
  );
  await user.type(field(en.create.form.topicLabel), "Agents");
  await user.type(field(en.create.form.audienceLabel), "Developers");
  await user.type(field(en.create.pov.thesisLabel), "Agents need tests");
  return user;
}

const source = (name: string): HTMLElement =>
  screen.getByRole("radio", { name: new RegExp(`^${name}`) });
const submitButton = (): HTMLElement =>
  screen.getByRole("button", { name: en.create.form.startCarousel });

async function describeCover(
  user: ReturnType<typeof userEvent.setup>,
): Promise<void> {
  await user.click(source(COPY.new.name));
  await user.type(
    screen.getByRole("textbox", { name: en.create.coverIdeas.label }),
    "In a café",
  );
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.stubGlobal("fetch", () =>
    Promise.resolve(Response.json({}, { status: 404 })),
  );
  m.photos = [{ id: PHOTO_ID, created_at: "2026-10-01T00:00:00Z" }];
  m.covers.mockResolvedValue({
    items: [
      { asset_id: COVER_ID, uses: 0, created_at: "2026-10-01T00:00:00Z" },
    ],
  });
  m.create.mockResolvedValue({ id: PROJECT_ID });
  m.generate.mockResolvedValue({ id: "g-1", status: "pending" });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("the cover of a new Ponto de Vista carousel", () => {
  // Scenario: The library photo is still the default
  it("starts with the library photo and names no saved cover", async () => {
    const user = await renderPov();
    expect(source(COPY.photo.name)).toHaveAttribute("aria-checked", "true");
    await waitFor(() => expect(submitButton()).toBeEnabled());
    await user.click(submitButton());

    await waitFor(() =>
      expect(m.push).toHaveBeenCalledWith(
        DASHBOARD_ROUTES.CREATE_WORKSPACE(PROJECT_ID),
      ),
    );
    expect(m.create.mock.calls[0]?.[0]).toMatchObject({
      hook_asset_id: PHOTO_ID,
    });
    expect(m.create.mock.calls[0]?.[0]).not.toHaveProperty("saved_cover_id");
    expect(m.generate).not.toHaveBeenCalled();
  });

  // Scenario: Create a carousel with a saved cover
  it("creates the carousel with the chosen saved cover", async () => {
    const user = await renderPov();
    await user.click(source(COPY.saved.name));
    expect(screen.getByText(COPY.savedRequired)).toBeVisible();
    expect(submitButton()).toBeDisabled();

    await user.click(await screen.findByRole("radio", { name: COVER_NAME }));
    expect(screen.queryByText(COPY.savedRequired)).toBeNull();
    expect(screen.queryByText(en.create.photo.title)).toBeNull();
    await user.click(submitButton());

    await waitFor(() =>
      expect(m.create).toHaveBeenCalledWith(
        expect.objectContaining({
          hook_asset_id: PHOTO_ID,
          saved_cover_id: COVER_ID,
        }),
      ),
    );
    expect(m.generate).not.toHaveBeenCalled();
  });

  // Scenario: Create a carousel with a saved cover
  it("keeps the photo section while the library has no photo", async () => {
    m.photos = [];
    const user = await renderPov();
    await user.click(source(COPY.saved.name));
    await user.click(await screen.findByRole("radio", { name: COVER_NAME }));
    expect(screen.getByText(en.create.photo.title)).toBeVisible();
    expect(submitButton()).toBeDisabled();
  });

  // Scenario: Create a carousel with a new cover
  it("asks for the cover only after a yes and once the carousel exists", async () => {
    const user = await renderPov();
    await describeCover(user);
    expect(submitButton()).toBeDisabled();
    await user.click(screen.getByRole("checkbox", { name: COPY.consent }));
    await waitFor(() => expect(submitButton()).toBeEnabled());
    await user.click(submitButton());

    await waitFor(() => expect(m.push).toHaveBeenCalledOnce());
    expect(m.generate).toHaveBeenCalledExactlyOnceWith({
      photo_ids: [PHOTO_ID],
      prompt: "In a café",
      confirmed: true,
    });
    expect(m.create.mock.invocationCallOrder[0]).toBeLessThan(
      m.generate.mock.invocationCallOrder[0] ?? 0,
    );
  });

  // Scenario: Create a carousel with a new cover
  it("asks again after the source changed", async () => {
    const user = await renderPov();
    await describeCover(user);
    await user.click(screen.getByRole("checkbox", { name: COPY.consent }));
    await user.click(source(COPY.photo.name));
    await user.click(source(COPY.new.name));
    expect(
      screen.getByRole("checkbox", { name: COPY.consent }),
    ).not.toBeChecked();
    expect(submitButton()).toBeDisabled();
  });

  // Scenario: The new cover is refused after the carousel was created
  it("says why there is no new cover and opens the carousel", async () => {
    m.generate.mockRejectedValue(refusal("cover_generation_monthly_cap"));
    const user = await renderPov();
    await describeCover(user);
    await user.click(screen.getByRole("checkbox", { name: COPY.consent }));
    await user.click(submitButton());

    expect(
      await screen.findByText((text) =>
        text.includes(en.publish.coverPicker.generate.errors.monthlyCap),
      ),
    ).toBeVisible();
    expect(m.push).not.toHaveBeenCalled();
    expect(
      screen.queryByRole("button", { name: en.create.form.startCarousel }),
    ).toBeNull();

    await user.click(screen.getByRole("button", { name: COPY.open }));
    expect(m.push).toHaveBeenCalledWith(
      DASHBOARD_ROUTES.CREATE_WORKSPACE(PROJECT_ID),
    );
    expect(m.create).toHaveBeenCalledOnce();
  });

  // Scenario: The chosen cover is gone
  it("says that the chosen cover is no longer available", async () => {
    m.create.mockRejectedValue(refusal("saved_cover_not_found"));
    const user = await renderPov();
    await user.click(source(COPY.saved.name));
    await user.click(await screen.findByRole("radio", { name: COVER_NAME }));
    await user.click(submitButton());
    expect(
      await screen.findByText((text) =>
        text.includes(en.create.errors.savedCoverGone),
      ),
    ).toBeVisible();
    expect(m.push).not.toHaveBeenCalled();
    expect(submitButton()).toBeEnabled();
  });

  // Scenario: The themes cannot be read (small-studio-fixes-ae0785)
  it("says that the themes could not be read", async () => {
    await renderPov();
    expect(await screen.findByText(en.loadProblem.palettes)).toBeVisible();
  });
});
