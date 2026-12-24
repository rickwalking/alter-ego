import { z } from "zod";
import { API_ENDPOINTS } from "@/constants/api";
import { isPersonalDeployment, servedCompanies } from "@/lib/deployment";
import { fetchOwnerResource } from "@/lib/owner-resource";
import { getStudioCompany } from "@/lib/studio-company";

const carouselCompanySchema = z.object({
  business_profile_key: z.string().nullish(),
});

/** The company a carousel's screens follow; null is the personal studio. */
export interface CarouselStudio {
  company: string | null;
}

/**
 * The studio of a carousel opened from another one, or null when the page
 * already is in the carousel's own. A carousel that cannot be read stays in the
 * page's studio, which shows its own error.
 */
export async function otherStudioOf(
  id: string,
): Promise<CarouselStudio | null> {
  const served = servedCompanies();
  if (!isPersonalDeployment() || served.length === 0) {
    return null;
  }
  const response = await fetchOwnerResource(API_ENDPOINTS.CAROUSEL_BY_ID(id));
  if (!response?.ok) {
    return null;
  }
  const parsed = carouselCompanySchema.safeParse(await response.json());
  if (!parsed.success) {
    return null;
  }
  const key = parsed.data.business_profile_key ?? null;
  const company = key && served.includes(key) ? key : null;
  return company === (await getStudioCompany()) ? null : { company };
}
