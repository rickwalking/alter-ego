import { useQuery, type UseQueryResult } from "@tanstack/react-query";
import { usePersonalDeployment } from "@/components/providers";
import { API_ENDPOINTS } from "@/constants/api";
import { apiCall } from "@/lib/api-client";
import {
  businessProfileSchema,
  type BusinessProfile,
} from "@/schemas/business-profile";

const BUSINESS_PROFILE_KEY = ["business-profile"] as const;

/** The deployment's profile. The personal studio never asks for it. */
export function useBusinessProfile(): UseQueryResult<BusinessProfile> {
  const personal = usePersonalDeployment();
  return useQuery({
    queryKey: BUSINESS_PROFILE_KEY,
    queryFn: () =>
      apiCall<BusinessProfile>(
        API_ENDPOINTS.BUSINESS_PROFILE,
        businessProfileSchema,
      ),
    enabled: !personal,
    staleTime: Infinity,
  });
}

/**
 * Whether the studio offers publishing. A company's profile must say so: while
 * it loads, or when it cannot be read, nothing is offered.
 */
export function usePublicationAllowed(): boolean {
  const personal = usePersonalDeployment();
  const { data } = useBusinessProfile();
  return personal || data?.publication_enabled === true;
}
