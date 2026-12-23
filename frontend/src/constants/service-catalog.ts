import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/** The query parameter that carries a service to `/book` and the scheduler. */
export const SERVICE_PARAM = "service";

/** What the booking page selects when a link names no known service. */
export const UNSURE = "unsure";

const USD = "USD";

export type ServiceId = "assessment" | "sprint" | "fractional" | "partner";

/** A service, or `unsure`. */
export type ServiceChoice = ServiceId | typeof UNSURE;

export interface ServicePrice {
  amount: number;
  currency: typeof USD;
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

function bookingPath(id: ServiceId): string {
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
      amount: 1500,
      currency: USD,
      unit: "assessment",
      type: "fixed",
      maxHours: null,
    },
    bookingPath: bookingPath("assessment"),
  },
  {
    id: "sprint",
    price: {
      amount: 5000,
      currency: USD,
      unit: "sprint",
      type: "from",
      maxHours: null,
    },
    bookingPath: bookingPath("sprint"),
  },
  {
    id: "fractional",
    price: {
      amount: 3000,
      currency: USD,
      unit: "month",
      type: "from",
      maxHours: 20,
    },
    bookingPath: bookingPath("fractional"),
  },
  { id: "partner", price: null, bookingPath: bookingPath("partner") },
];
