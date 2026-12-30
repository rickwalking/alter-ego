import type { Companies, SeenCompany } from "@/schemas/studio-companies";
import { LIMITS_PRESETS } from "./constants";

/** What a call sent. */
export function sentBody(call: readonly unknown[] | undefined): unknown {
  const init = call?.[2] as { body: string };
  return JSON.parse(init.body);
}

export const ANA: SeenCompany = {
  key: "c-ana000000001",
  name: "Ana Fotografia",
  limits: { ...LIMITS_PRESETS.normal, requests_per_day: null },
  used: { carousels: 4, carousels_in_month: 31, images: 2, requests: 9 },
  people: 2,
  since: "2026-12-24T12:00:00Z",
  palette: ["#264653", "#e76f51"],
};

const TOGETHER: SeenCompany = {
  ...ANA,
  key: "all",
  name: "all",
  people: 0,
  since: null,
  palette: [],
};

export const COMPANIES: Companies = {
  companies: [ANA],
  together: TOGETHER,
  waiting: [
    {
      key: "c-bia000000001",
      name: "Bia Doces",
      email: "bia@example.com",
      limits: LIMITS_PRESETS.test,
      created_at: "2026-12-20T12:00:00Z",
      expires_at: "2099-01-05T12:00:00Z",
    },
  ],
};

export const LINK = {
  key: "c-bia000000001",
  token: "secret-token",
  expires_at: "2099-01-05T12:00:00Z",
};
