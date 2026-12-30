import { redirect } from "next/navigation";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { isCreatedCompany } from "@/lib/deployment";
import { getStudioCompany } from "@/lib/studio-company";
import { StudioSettingsPage } from "@/modules/studio-companies";

/** What the studio was set up with. Only a company created in the studio has it. */
export default async function Page(): Promise<React.ReactElement> {
  if (!isCreatedCompany(await getStudioCompany())) {
    redirect(DASHBOARD_ROUTES.CREATE);
  }
  return <StudioSettingsPage />;
}
