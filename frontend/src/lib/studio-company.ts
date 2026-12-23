import { headers } from "next/headers";
import { COMPANY_HEADER } from "@/constants/studio-company";
import { isPersonalDeployment, servedCompanies } from "@/lib/deployment";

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

/** Whether this page is the personal site or studio. */
export async function isPersonalPage(): Promise<boolean> {
  return isPersonalDeployment() && (await getStudioCompany()) === null;
}
