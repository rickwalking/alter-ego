import { headers } from "next/headers";
import { COMPANY_HEADER, GUEST_COMPANY } from "@/constants/studio-company";
import { HTTP_HEADER_HOST } from "@/constants/auth";
import {
  isPersonalDeployment,
  isStudioHost,
  servesCompany,
  studioHost,
} from "@/lib/deployment";

/**
 * The company this page works as, or null for the installation's own profile.
 * The middleware sets the header on dashboard pages only, after checking the
 * user, so a public page is never a company's.
 */
export async function getStudioCompany(): Promise<string | null> {
  if (!isPersonalDeployment()) {
    return null;
  }
  const company = (await headers()).get(COMPANY_HEADER);
  return company && servesCompany(company) ? company : null;
}

/** Whether this is the page an invited person sets their studio up on. */
async function isGuestPage(): Promise<boolean> {
  return (await headers()).get(COMPANY_HEADER) === GUEST_COMPANY;
}

/** Whether this page is the personal site or studio. */
export async function isPersonalPage(): Promise<boolean> {
  if (
    !isPersonalDeployment() ||
    (await getStudioCompany()) !== null ||
    (await isGuestPage())
  ) {
    return false;
  }
  return (
    studioHost() === null ||
    !isStudioHost((await headers()).get(HTTP_HEADER_HOST))
  );
}
