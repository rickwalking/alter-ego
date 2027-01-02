"use client";

import { useDeployment } from "@/components/providers";

/** Whether the page shows the rubrics of a served company, not the owner's. */
export function useOfCompany(): boolean {
  return useDeployment().company !== null;
}
