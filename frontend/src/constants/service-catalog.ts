import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import type { SupportedLocale } from "@/i18n/config";

/** The query parameter that carries a service to `/book` and the scheduler. */
export const SERVICE_PARAM = "service";

/** What the booking page selects when a link names no known service. */
export const UNSURE = "unsure";

/** The currency of the prices in each interface language. */
export const PRICE_CURRENCY: Record<SupportedLocale, string> = {
  en: "USD",
  pt: "BRL",
};

export type ServiceId = "assessment" | "sprint" | "fractional" | "partner";

/** The partnership with agencies, which has its own page and no published price. */
export const AGENCY_SERVICE = "partner" satisfies ServiceId;

/** A service, or `unsure`. */
export type ServiceChoice = ServiceId | typeof UNSURE;

export interface ServicePrice {
  /** Set for each language, not converted. See `PRICE_CURRENCY`. */
  amount: Record<SupportedLocale, number>;
  unit: "assessment" | "sprint" | "month";
  /** `fixed` is the whole price; `from` is where the price starts. */
  type: "fixed" | "from";
  /** Hours included in each unit, when they are limited. */
  maxHours: number | null;
}

export interface Service {
  id: ServiceId;
  /** Null when the service publishes no price. */
  price: ServicePrice | null;
  bookingPath: string;
}

/** The booking page with a service selected. */
export function bookingPath(id: ServiceId): string {
  return `${PUBLIC_ROUTE_PATHS.BOOK}?${SERVICE_PARAM}=${id}`;
}

/**
 * The services on offer, in display order, and the only place their prices are
 * written. Names and texts are in the `services` messages, under the same ids.
 */
export const SERVICE_CATALOG: readonly Service[] = [
  {
    id: "assessment",
    price: {
      amount: { en: 1500, pt: 2500 },
      unit: "assessment",
      type: "fixed",
      maxHours: null,
    },
    bookingPath: bookingPath("assessment"),
  },
  {
    id: "sprint",
    price: {
      amount: { en: 5000, pt: 8000 },
      unit: "sprint",
      type: "from",
      maxHours: null,
    },
    bookingPath: bookingPath("sprint"),
  },
  {
    id: "fractional",
    price: {
      amount: { en: 3000, pt: 5000 },
      unit: "month",
      type: "from",
      maxHours: 20,
    },
    bookingPath: bookingPath("fractional"),
  },
  { id: "partner", price: null, bookingPath: bookingPath("partner") },
];
