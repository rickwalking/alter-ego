import { useQuery, type UseQueryResult } from "@tanstack/react-query";
import { API_ENDPOINTS } from "@/constants/api";
import { apiCall } from "@/lib/api-client";
import {
  companyChoicesSchema,
  type CompanyChoice,
} from "@/schemas/business-profile";

const COMPANY_CHOICES_KEY = ["business-profile-choices"] as const;

/** The companies an administrator can choose; the installation's own is first. */
export function useCompanyChoices(): UseQueryResult<CompanyChoice[]> {
  return useQuery({
    queryKey: COMPANY_CHOICES_KEY,
    queryFn: () =>
      apiCall<CompanyChoice[]>(
        API_ENDPOINTS.BUSINESS_PROFILE_CHOICES,
        companyChoicesSchema,
      ),
    staleTime: Infinity,
  });
}
