/** Site-wide `<title>` and description (root layout, and the og:description fallback). */
export const SITE_TITLE = "Pedro Marins · Alter Ego";
export const SITE_DESCRIPTION =
  "An intelligent assistant that knows everything about my career, experience, and skills. Dive into my knowledge base, explore carousels, and read curated tech content.";

/** The tab and home screen icons of the personal site (`public/`). */
export const SITE_ICONS = {
  icon: [
    { url: "/favicon.ico", sizes: "48x48" },
    { url: "/icon.svg", type: "image/svg+xml" },
  ],
  apple: "/apple-touch-icon.png",
};
/** A company's studio shows no personal mark. */
export const COMPANY_ICONS = {
  icon: { url: "/company-icon.svg", type: "image/svg+xml" },
};
