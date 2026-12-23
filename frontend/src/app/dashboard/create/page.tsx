"use client";

import { usePersonalDeployment } from "@/components/providers";
import { CompanyCreate } from "@/app/dashboard/create/company/company-create";
import { PersonalCreate } from "@/app/dashboard/create/personal-create";

/** The create screen: the personal wizard, or the company's profile form. */
export default function CreateCarouselPage(): React.ReactElement {
  return usePersonalDeployment() ? <PersonalCreate /> : <CompanyCreate />;
}
