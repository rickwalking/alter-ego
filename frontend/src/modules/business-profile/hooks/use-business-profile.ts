import { useQuery, type UseQueryResult } from "@tanstack/react-query";
import { useDeployment } from "@/components/providers";
import { API_ENDPOINTS } from "@/constants/api";
import { apiCall } from "@/lib/api-client";
import {
  businessProfileSchema,
  type BusinessProfile,
} from "@/schemas/business-profile";

const BUSINESS_PROFILE_KEY = "business-profile";

function useProfileQuery(enabled: boolean): UseQueryResult<BusinessProfile> {
  const { company } = useDeployment();
  return useQuery({
    queryKey: [BUSINESS_PROFILE_KEY, company],
    queryFn: () =>
      apiCall<BusinessProfile>(
        API_ENDPOINTS.BUSINESS_PROFILE,
        businessProfileSchema,
      ),
    enabled,
    staleTime: Infinity,
  });
}

/** The company's profile. The personal studio never asks for it. */
export function useBusinessProfile(): UseQueryResult<BusinessProfile> {
  return useProfileQuery(!useDeployment().personal);
}

/**
 * Whether the studio offers publishing. A company's profile must say so: while
 * it loads, or when it cannot be read, nothing is offered. A company the
 * personal installation serves never publishes, whatever its profile says.
 */
export function usePublicationAllowed(): boolean {
  const { personal, company } = useDeployment();
  const { data } = useProfileQuery(!personal && company === null);
  return personal || (company === null && data?.publication_enabled === true);
}
