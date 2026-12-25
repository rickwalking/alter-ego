import { headers } from "next/headers";
import { COMPANY_HEADER } from "@/constants/studio-company";
import { HTTP_HEADER_HOST } from "@/constants/auth";
import {
  isPersonalDeployment,
  isStudioHost,
  servedCompanies,
  studioHost,
} from "@/lib/deployment";

/**
 * The company this page works as, or null for the installation's own profile.
 * The middleware sets the header on dashboard pages only, after checking the
 * user, so a public page is never a company's.
 */
export async function getStudioCompany(): Promise<string | null> {
  const served = servedCompanies();
  if (served.length === 0) {
    return null;
  }
  const company = (await headers()).get(COMPANY_HEADER);
  return company && served.includes(company) ? company : null;
}

/**
 * Whether this page is the personal site or studio. The request is read only when
 * the studio has an address of its own, so other installations render as before.
 */
export async function isPersonalPage(): Promise<boolean> {
  if (!isPersonalDeployment() || (await getStudioCompany()) !== null) {
    return false;
  }
  return (
    studioHost() === null ||
    !isStudioHost((await headers()).get(HTTP_HEADER_HOST))
  );
}
