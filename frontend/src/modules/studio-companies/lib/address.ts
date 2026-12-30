import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/** The page an invited person opens. The token follows `#`, so no server or log sees it. */
export function invitationAddress(
  token: string,
  studioAddress: string | null,
): string {
  const start = studioAddress ?? window.location.origin;
  return `${start}${PUBLIC_ROUTE_PATHS.INVITATION}#${token}`;
}
