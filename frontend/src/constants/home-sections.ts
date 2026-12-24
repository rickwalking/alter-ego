import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/** The homepage sections that other pages link to, by element id. */
export const HOME_SECTION = {
  SERVICES: "services",
  WORK: "work",
  ABOUT: "about",
} as const;

export type HomeSection = (typeof HOME_SECTION)[keyof typeof HOME_SECTION];

/** The address of a homepage section, from any page. */
export function homeSectionPath(section: HomeSection): string {
  return `${PUBLIC_ROUTE_PATHS.HOME}#${section}`;
}
