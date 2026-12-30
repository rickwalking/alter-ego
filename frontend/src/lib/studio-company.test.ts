/** Gherkin: tests/features/dashboard-companies-ae0685.feature */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const request = vi.hoisted(() => ({
  company: null as string | null,
  host: "owner.example.com",
}));
const fetchOwnerResource = vi.hoisted(() => vi.fn());
vi.mock("next/headers", () => ({
  headers: () =>
    Promise.resolve({
      get: (name: string) =>
        name === "x-studio-company" ? request.company : request.host,
    }),
}));
vi.mock("@/lib/owner-resource", () => ({ fetchOwnerResource }));

import { otherStudioOf } from "./carousel-company";
import { getStudioCompany, isPersonalPage } from "./studio-company";

const COMPANY = "seguros-teste";
const ID = "0f8fad5b-d9cb-469f-a165-70867728950e";

function carouselOf(key: string | null): void {
  fetchOwnerResource.mockResolvedValue({
    ok: true,
    json: () => Promise.resolve({ id: ID, business_profile_key: key }),
  });
}

beforeEach(() => {
  request.company = null;
  request.host = "owner.example.com";
  fetchOwnerResource.mockReset();
  vi.stubEnv("BUSINESS_PROFILE_KEY", "");
  vi.stubEnv("BUSINESS_PROFILE_TENANTS", COMPANY);
});
afterEach(() => vi.unstubAllEnvs());

describe("the company of a page", () => {
  // Scenario: Choosing a company
  it("is the one the middleware checked", async () => {
    request.company = COMPANY;
    expect(await getStudioCompany()).toBe(COMPANY);
    expect(await isPersonalPage()).toBe(false);
  });

  // Scenario: A visitor of the studio address
  it("is neutral on the studio's own address before anyone signs in", async () => {
    vi.stubEnv("STUDIO_HOST", "studio.example.com");
    expect(await isPersonalPage()).toBe(true);
    request.host = "studio.example.com";
    expect(await isPersonalPage()).toBe(false);
    expect(await getStudioCompany()).toBeNull();
  });

  // Scenario: A choice that is not served
  it.each([null, "", "nobody"])("is personal for %j", async (company) => {
    request.company = company;
    expect(await getStudioCompany()).toBeNull();
    expect(await isPersonalPage()).toBe(true);
  });

  // Scenario: No companies listed
  it("is personal when no company is listed", async () => {
    vi.stubEnv("BUSINESS_PROFILE_TENANTS", "");
    request.company = COMPANY;
    expect(await isPersonalPage()).toBe(true);
  });

  it("is never personal on a company deployment", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "seguros-de-vida");
    request.company = COMPANY;
    expect(await getStudioCompany()).toBeNull();
    expect(await isPersonalPage()).toBe(false);
  });
});

describe("a carousel opened from another studio", () => {
  // Scenario: A carousel of another company
  it("keeps its own company", async () => {
    carouselOf(COMPANY);
    expect(await otherStudioOf(ID)).toEqual({ company: COMPANY });
    request.company = COMPANY;
    for (const key of ["pedro", null]) {
      carouselOf(key);
      expect(await otherStudioOf(ID)).toEqual({ company: null });
    }
  });

  // Scenario: A carousel of another company
  it("needs nothing more in its own studio", async () => {
    carouselOf("pedro");
    expect(await otherStudioOf(ID)).toBeNull();
    request.company = COMPANY;
    carouselOf(COMPANY);
    expect(await otherStudioOf(ID)).toBeNull();
  });

  it.each([
    null,
    { ok: false },
    { ok: true, json: () => Promise.resolve({ business_profile_key: 1 }) },
  ])("stays in the page's studio when it cannot be read", async (answer) => {
    fetchOwnerResource.mockResolvedValue(answer);
    expect(await otherStudioOf(ID)).toBeNull();
  });

  // Scenario: No companies listed
  it("is not even read on a company deployment", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "seguros-de-vida");
    expect(await otherStudioOf(ID)).toBeNull();
    expect(fetchOwnerResource).not.toHaveBeenCalled();
  });
});
