/** Pedro's public profiles, the only contact the public site gives. */
export const SOCIAL_LINKS = {
  LINKEDIN: "https://www.linkedin.com/in/pedro-marins-179971ba",
  GITHUB: "https://github.com/rickwalking",
  INSTAGRAM: "https://www.instagram.com/pedromarins.ai",
} as const;

/** The profiles in display order. The names are brands, the same in every language. */
export const SOCIAL_PROFILES = [
  { name: "LinkedIn", href: SOCIAL_LINKS.LINKEDIN },
  { name: "GitHub", href: SOCIAL_LINKS.GITHUB },
  { name: "Instagram", href: SOCIAL_LINKS.INSTAGRAM },
] as const;

/** The privacy policy of Cal.com, which takes the bookings. */
export const SCHEDULER_PRIVACY_URL = "https://cal.com/privacy";
