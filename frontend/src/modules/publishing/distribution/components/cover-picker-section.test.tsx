import type { z } from "zod";
import { it, expect, vi, beforeEach, describe } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement, type ReactNode } from "react";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import {
  COVER_REVIEW_NOT_REOPENED,
  COVER_SWITCH_REQUIRES_REVIEW,
} from "@/modules/publishing/distribution/constants";
import { CoverPickerSection } from "./cover-picker-section";

/**
 * Gherkin: frontend/tests/features/publish-cover-picker-ae0445.feature and
 * frontend/tests/features/workflow-lock-version-ae0447.feature (backend
 * contract: backend/tests/features/carousel_cover_pick_ae0445.feature and
 * backend/tests/features/reopen_review_on_cover_switch_ae0597.feature).
 */

vi.mock("next-intl", () => ({
  useTranslations: vi.fn(() => {
    const entries: Record<string, string> = {
      title: "Capa (slide 1)",
      description: "Troque a foto do slide 1.",
      offerLabel: "Capa sugerida pelo GrokBot",
      offerShort: "GrokBot",
      current: "Atual",
      switching: "Trocando a capa…",
      success: "Capa trocada.",
      reopened: "Capa trocada. Aprove de novo.",
      conflict: "Recarregue a página.",
      failed: "Não foi possível trocar a capa.",
      requiresReview: "A capa não pode mudar sem nova revisão.",
      reviewNotReopened: "A revisão não reabriu.",
      loadFailed: "Não foi possível carregar as fotos.",
      empty: "Nenhuma foto na biblioteca.",
    };
    return (key: string, values?: Record<string, number>) =>
      key === "photoLabel"
        ? `Foto ${String(values?.number)}`
        : (entries[key] ?? key);
  }),
}));

vi.mock("@/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api-client")>();
  const apiCall = vi.fn<typeof actual.apiCall>();
  const apiCallOwnerOnly = ((url: string, schema: z.ZodType) =>
    apiCall(url, schema)) as typeof actual.apiCallOwnerOnly;
  return { ...actual, apiCall, apiCallOwnerOnly };
});

import { apiCall, ApiError } from "@/lib/api-client";

const mockApiCall = vi.mocked(apiCall);
const PROJECT = "p-1";
const OPTIONS = {
  project_id: PROJECT,
  current_asset_id: "a",
  options: [
    { asset_id: "a", source: "library", kind: "" },
    { asset_id: "b", source: "library", kind: "" },
    { asset_id: "g", source: "offer", kind: "ai_image" },
  ],
};

const GENERATIONS = {
  carousel_used: 0,
  carousel_cap: 4,
  month_used: 0,
  month_cap: 100,
  carousel_attempts: 0,
  carousel_attempt_cap: 12,
  month_attempts: 0,
  month_attempt_cap: 300,
  generations: [],
};

function routeApi(options: unknown, pick?: unknown, lockVersion = 7): void {
  mockApiCall.mockImplementation((url: string) => {
    if (url === API_ENDPOINTS.CAROUSEL_WORKFLOW_STATE(PROJECT)) {
      return Promise.resolve({ lock_version: lockVersion });
    }
    if (url === API_ENDPOINTS.CAROUSEL_COVER_GENERATIONS(PROJECT)) {
      return Promise.resolve(GENERATIONS);
    }
    const answer =
      url === API_ENDPOINTS.CAROUSEL_COVER_OPTIONS(PROJECT) ? options : pick;
    if (answer instanceof Error) {
      return Promise.reject(answer);
    }
    return Promise.resolve(answer);
  });
}

function renderSection(onSwitched = vi.fn()): {
  onSwitched: typeof onSwitched;
} {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  function Wrapper({ children }: { children: ReactNode }): React.ReactElement {
    return createElement(QueryClientProvider, { client }, children);
  }
  render(<CoverPickerSection projectId={PROJECT} onSwitched={onSwitched} />, {
    wrapper: Wrapper,
  });
  return { onSwitched };
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("CoverPickerSection", () => {
  /** Scenario: The options are thumbnails with the current photo marked */
  it("lists the options as radios with the current one checked", async () => {
    routeApi(OPTIONS);
    renderSection();
    const radios = await screen.findAllByRole("radio");
    expect(radios).toHaveLength(3);
    expect(
      screen.getByRole("radiogroup", { name: "Capa (slide 1)" }),
    ).toBeTruthy();
    const current = screen.getByRole("radio", { name: "Foto 1 (Atual)" });
    expect(current.getAttribute("aria-checked")).toBe("true");
    expect(
      screen
        .getByRole("radio", { name: "Foto 2" })
        .getAttribute("aria-checked"),
    ).toBe("false");
    expect(
      screen.getByRole("radio", { name: "Capa sugerida pelo GrokBot" }),
    ).toBeTruthy();
    expect(screen.getByText("GrokBot")).toBeTruthy();
  });

  /** Scenario: A finished generation appears as a cover option */
  it("labels a generated cover and offers the library photos to Grok", async () => {
    routeApi({
      ...OPTIONS,
      options: [
        ...OPTIONS.options,
        { asset_id: "m", source: "generated", kind: "ai_image" },
      ],
    });
    renderSection();

    expect(
      await screen.findByRole("radio", { name: "generatedLabel" }),
    ).toBeTruthy();
    expect(screen.getByText("generatedShort")).toBeTruthy();
    expect(await screen.findAllByRole("checkbox")).toHaveLength(2);
  });

  /** Scenario: Choosing another photo switches the cover and refreshes the previews */
  /** Scenario: The picker is keyboard accessible */
  it("switches with the lock version, shows progress, then refreshes", async () => {
    let finish: (value: unknown) => void = (_value) => undefined;
    const pending = new Promise((resolve) => {
      finish = resolve;
    });
    routeApi(OPTIONS, pending);
    const { onSwitched } = renderSection();
    const user = userEvent.setup();
    const second = await screen.findByRole("radio", { name: "Foto 2" });
    second.focus();
    await user.keyboard("{Enter}");

    expect(mockApiCall).toHaveBeenCalledWith(
      API_ENDPOINTS.CAROUSEL_COVER(PROJECT),
      expect.anything(),
      {
        method: HTTP_METHODS.PUT,
        body: JSON.stringify({ asset_id: "b", expected_version: 7 }),
      },
    );
    expect(await screen.findByText("Trocando a capa…")).toBeTruthy();
    expect((second as HTMLButtonElement).disabled).toBe(true);

    finish({
      project_id: PROJECT,
      status: "switched",
      current_asset_id: "b",
      artifact_version: "sha256-new",
    });
    expect(await screen.findByText("Capa trocada.")).toBeTruthy();
    expect(onSwitched).toHaveBeenCalledWith("sha256-new");
  });

  // Scenario: A cover switch reopens the review of an approved carousel
  it("says an approved carousel is back in final review", async () => {
    routeApi(OPTIONS, {
      project_id: PROJECT,
      status: "switched",
      current_asset_id: "b",
      artifact_version: "sha256-new",
      review_reopened: true,
    });
    renderSection();
    await userEvent.click(await screen.findByRole("radio", { name: "Foto 2" }));
    expect(
      await screen.findByText("Capa trocada. Aprove de novo."),
    ).toBeTruthy();
  });

  it("passes a null artifact version through", async () => {
    routeApi(OPTIONS, {
      project_id: PROJECT,
      status: "switched",
      current_asset_id: "g",
    });
    const { onSwitched } = renderSection();
    await userEvent.click(
      await screen.findByRole("radio", { name: "Capa sugerida pelo GrokBot" }),
    );
    await waitFor(() => expect(onSwitched).toHaveBeenCalledWith(null));
  });

  /** Scenario: Choosing the current photo does nothing */
  it("ignores a click on the current photo", async () => {
    routeApi(OPTIONS);
    renderSection();
    await userEvent.click(
      await screen.findByRole("radio", { name: "Foto 1 (Atual)" }),
    );
    const urls = mockApiCall.mock.calls.map(([url]) => url);
    expect(urls).toContain(API_ENDPOINTS.CAROUSEL_COVER_OPTIONS(PROJECT));
    expect(urls).not.toContain(API_ENDPOINTS.CAROUSEL_WORKFLOW_STATE(PROJECT));
    expect(urls).not.toContain(API_ENDPOINTS.CAROUSEL_COVER(PROJECT));
  });

  /** Scenario: A version conflict shows a reload hint */
  /** Scenario: The pick sends the server's current version, not page state */
  it("reads the current lock version right before the switch", async () => {
    routeApi(
      OPTIONS,
      {
        project_id: PROJECT,
        status: "switched",
        current_asset_id: "b",
        artifact_version: "sha256-new",
      },
      11,
    );
    renderSection();
    const user = userEvent.setup();
    await user.click(await screen.findByRole("radio", { name: "Foto 2" }));

    expect(mockApiCall).toHaveBeenCalledWith(
      API_ENDPOINTS.CAROUSEL_WORKFLOW_STATE(PROJECT),
      expect.anything(),
    );
    expect(mockApiCall).toHaveBeenCalledWith(
      API_ENDPOINTS.CAROUSEL_COVER(PROJECT),
      expect.anything(),
      {
        method: HTTP_METHODS.PUT,
        body: JSON.stringify({ asset_id: "b", expected_version: 11 }),
      },
    );
  });

  it("shows the reload hint on a 409", async () => {
    routeApi(OPTIONS, new ApiError(409, "version_conflict"));
    renderSection();
    await userEvent.click(await screen.findByRole("radio", { name: "Foto 2" }));
    expect((await screen.findByRole("alert")).textContent).toBe(
      "Recarregue a página.",
    );
  });

  // Scenario: The picker explains that a published carousel cannot change
  it("explains a published carousel", async () => {
    const refused = new ApiError(409, "refused");
    refused.detail = COVER_SWITCH_REQUIRES_REVIEW;
    routeApi(OPTIONS, refused);
    renderSection();
    await userEvent.click(await screen.findByRole("radio", { name: "Foto 2" }));
    expect((await screen.findByRole("alert")).textContent).toBe(
      "A capa não pode mudar sem nova revisão.",
    );
  });

  // Scenario: A switch that cannot reopen the review refuses an approved carousel
  it("explains a review that could not reopen", async () => {
    const refused = new ApiError(409, "refused");
    refused.detail = COVER_REVIEW_NOT_REOPENED;
    routeApi(OPTIONS, refused);
    renderSection();
    await userEvent.click(await screen.findByRole("radio", { name: "Foto 2" }));
    expect((await screen.findByRole("alert")).textContent).toBe(
      "A revisão não reabriu.",
    );
  });

  /** Scenario: Any other failure is visible */
  it("keeps the generic failure for an error that is not an ApiError", async () => {
    routeApi(OPTIONS, new Error("network down"));
    renderSection();
    await userEvent.click(await screen.findByRole("radio", { name: "Foto 2" }));
    expect((await screen.findByRole("alert")).textContent).toBe(
      "Não foi possível trocar a capa.",
    );
  });

  /** Scenario: Any other failure is visible */
  it("shows the generic failure otherwise", async () => {
    routeApi(OPTIONS, new ApiError(422, "cover_pick_asset_not_allowed"));
    renderSection();
    await userEvent.click(await screen.findByRole("radio", { name: "Foto 2" }));
    expect((await screen.findByRole("alert")).textContent).toBe(
      "Não foi possível trocar a capa.",
    );
  });

  /** Scenario: An empty library explains where to add photos */
  it("explains an empty library", async () => {
    routeApi({ project_id: PROJECT, current_asset_id: null, options: [] });
    renderSection();
    expect(await screen.findByRole("note")).toBeTruthy();
    expect(screen.queryByRole("radiogroup")).toBeNull();
  });

  /** Scenario: The options failing to load is visible */
  it("shows a load failure", async () => {
    routeApi(new ApiError(422, "cover_pick_not_pov"));
    renderSection();
    expect((await screen.findByRole("alert")).textContent).toBe(
      "Não foi possível carregar as fotos.",
    );
  });
});

describe("the saved covers of the publish step", () => {
  const SAVED = {
    ...OPTIONS,
    options: [
      ...OPTIONS.options,
      { asset_id: "s1", source: "saved", kind: "ai_image" },
    ],
  };
  const LIBRARY = {
    items: ["s1", "other"].map((asset_id) => ({
      asset_id,
      uses: 1,
      created_at: "2026-10-01T00:00:00Z",
    })),
  };
  const PICKED = {
    project_id: PROJECT,
    status: "completed",
    current_asset_id: "s1",
    artifact_version: "v2",
  };

  function routeSaved(
    options: unknown,
    library: () => Promise<unknown> = () => Promise.resolve(LIBRARY),
  ): void {
    routeApi(options, PICKED);
    const route = mockApiCall.getMockImplementation();
    mockApiCall.mockImplementation((url, ...rest) =>
      url === API_ENDPOINTS.SAVED_COVERS
        ? library()
        : (route?.(url, ...rest) ?? Promise.reject(new Error(url))),
    );
  }

  /** Scenario: Use a saved cover on the publish step (saved-covers-ae0688.feature) */
  it("puts a saved cover on slide 1 and leaves the others out", async () => {
    routeSaved(SAVED);
    const { onSwitched } = renderSection();
    const cover = await screen.findByRole("radio", { name: /^label/ });
    expect(screen.getAllByRole("radio")).toHaveLength(4);

    await userEvent.setup().click(cover);
    await waitFor(() => expect(onSwitched).toHaveBeenCalledWith("v2"));
    expect(mockApiCall).toHaveBeenCalledWith(
      API_ENDPOINTS.CAROUSEL_COVER(PROJECT),
      expect.anything(),
      {
        method: HTTP_METHODS.PUT,
        body: JSON.stringify({ asset_id: "s1", expected_version: 7 }),
      },
    );
  });

  /** Scenario: The publish step without saved covers (saved-covers-ae0688.feature) */
  it("shows no saved covers when the carousel has none to use", async () => {
    routeSaved(OPTIONS);
    renderSection();
    expect(await screen.findAllByRole("radio")).toHaveLength(3);
    expect(screen.queryByRole("radio", { name: /^label/ })).toBeNull();
  });

  /** Scenario: The saved covers are loading on the publish step (saved-covers-follow-ups-ae0702.feature) */
  it("says that the saved covers are loading", async () => {
    routeSaved(SAVED, () => new Promise(() => undefined));
    renderSection();
    expect(await screen.findByRole("status")).toHaveTextContent("loading");
    expect(screen.queryByRole("radio", { name: /^label/ })).toBeNull();
  });

  /** Scenario: The saved covers do not load on the publish step (saved-covers-follow-ups-ae0702.feature) */
  it("says that the saved covers did not load", async () => {
    routeSaved(SAVED, () => Promise.reject(new Error("offline")));
    renderSection();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Não foi possível carregar",
    );
    expect(screen.getAllByRole("radio")).toHaveLength(3);
  });

  /** Scenario: No empty block on someone else's carousel (saved-covers-follow-ups-ae0702.feature) */
  it("shows no block when the library has none of the covers", async () => {
    const request = { answer: vi.fn<(library: unknown) => void>() };
    routeSaved(
      SAVED,
      () =>
        new Promise((resolve) => request.answer.mockImplementation(resolve)),
    );
    renderSection();
    expect(await screen.findAllByRole("radio")).toHaveLength(3);
    expect(screen.getAllByRole("heading", { level: 4 })).toHaveLength(2);
    request.answer({ items: [] });
    await waitFor(() =>
      expect(screen.getAllByRole("heading", { level: 4 })).toHaveLength(1),
    );
  });
});
