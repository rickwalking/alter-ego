/** Cookie of the company an administrator chose. The server checks it on every request. */
export const COMPANY_COOKIE = "studio_company";
/** How long the choice is remembered: 30 days, in seconds. */
export const COMPANY_COOKIE_MAX_AGE = 60 * 60 * 24 * 30;
/** Request header that carries a checked choice from the middleware to the pages. */
export const COMPANY_HEADER = "x-studio-company";
