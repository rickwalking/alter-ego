import type { AbstractIntlMessages } from "next-intl";

/** Screens a company deployment does not have, and whose text is personal. */
const PERSONAL_NAMESPACES: ReadonlySet<string> = new Set([
  "home",
  "chat",
  "carousels",
  "privacy",
  "services",
  "booking",
  "partners",
]);

function merged(
  base: AbstractIntlMessages,
  overrides: AbstractIntlMessages,
): AbstractIntlMessages {
  const result: AbstractIntlMessages = { ...base };
  for (const [key, value] of Object.entries(overrides)) {
    const current = result[key];
    result[key] =
      typeof value === "object" && typeof current === "object"
        ? merged(current, value)
        : value;
  }
  return result;
}

/** The interface text of a company deployment: no personal name or wording. */
export function companyMessages(
  messages: AbstractIntlMessages,
  overrides: AbstractIntlMessages,
): AbstractIntlMessages {
  const shared = Object.fromEntries(
    Object.entries(messages).filter(([key]) => !PERSONAL_NAMESPACES.has(key)),
  );
  return merged(shared, overrides);
}
