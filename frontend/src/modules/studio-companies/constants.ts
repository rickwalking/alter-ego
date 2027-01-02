import type {
  CompanyLimits,
  InsuranceAnswers,
  StudioAnswers,
} from "@/schemas/studio-companies";
import type { AmountField, InsuranceFact, LimitsPreset } from "./types";

/** The key of the row that holds the ceiling of every company together. */
export const ALL_COMPANIES = "all";

/** The most the API takes for one limit. */
export const MOST_OF_A_LIMIT = 10_000;
/** From this share of a limit on, its bar warns. */
export const NEARLY_USED_UP = 0.8;

/** The limits that are numbers, in the order they are shown. */
export const AMOUNT_FIELDS: readonly AmountField[] = [
  "carousels_per_day",
  "carousels_per_month",
  "images_per_day",
  "requests_per_day",
  "people",
];

const TEST_LIMITS: CompanyLimits = {
  carousels_per_day: 3,
  carousels_per_month: 40,
  images_per_day: 10,
  requests_per_day: 50,
  people: 3,
  autopilot: false,
  paused: false,
};

/** The limits an invitation can start with. */
export const LIMITS_PRESETS: Readonly<Record<LimitsPreset, CompanyLimits>> = {
  test: TEST_LIMITS,
  normal: {
    carousels_per_day: 5,
    carousels_per_month: 100,
    images_per_day: 20,
    requests_per_day: 100,
    people: 5,
    autopilot: true,
    paused: false,
  },
};

/** What a limit starts from when "no limit" is turned off. */
export const FIRST_LIMITS = TEST_LIMITS;

/** Ready pairs of colors: the main one writes, the accent is the background of a cover. */
export const COLOR_PAIRS: readonly StudioAnswers["colors"][] = [
  { main: "#264653", accent: "#e76f51" },
  { main: "#7a2e1d", accent: "#f0a58a" },
  { main: "#1f3a2e", accent: "#e0703c" },
  { main: "#3b2f7d", accent: "#ff9f68" },
];

export const EMPTY_ANSWERS: StudioAnswers = {
  name: "",
  handle: null,
  about: "",
  audience: "",
  speaker: "company",
  colors: { main: "#264653", accent: "#e76f51" },
  insurance: null,
};

/** A first no; a yes starts from it too. */
export const NO_INSURANCE: InsuranceAnswers = {
  sells: false,
  asked_again: false,
  registration: null,
  insurer: null,
  approver_name: null,
  approver_role: null,
};

/** The facts without which an insurance company does not publish. */
export const INSURANCE_FACTS: readonly InsuranceFact[] = [
  "registration",
  "insurer",
  "approver_name",
  "approver_role",
];

/** The API asks the insurance question again: a no does not fit the other answers. */
export const ASK_AGAIN = "company_insurance_ask_again";

/** What the API takes for each answer. */
export const ANSWER_LENGTH = {
  name: { min: 2, max: 60 },
  line: { min: 3, max: 300 },
  handle: { min: 0, max: 31 },
  fact: { min: 3, max: 120 },
  registration: { min: 3, max: 40 },
} as const;

export const PASSWORD_LENGTH = { min: 12, max: 128 } as const;

/** The refusals of an invitation that have words of their own. */
export const INVITATION_PROBLEMS: ReadonlySet<string> = new Set([
  "invitation_not_valid",
  "user_email_exists",
  ASK_AGAIN,
]);
