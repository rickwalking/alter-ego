import { redirect } from "next/navigation";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { getStudioCompany } from "@/lib/studio-company";
import { CompanyInstagramPage } from "@/modules/publishing";

/** The Instagram account of a company. The owner's own is set up elsewhere. */
export default async function Page(): Promise<React.ReactElement> {
  if ((await getStudioCompany()) === null) {
    redirect(DASHBOARD_ROUTES.CREATE);
  }
  return <CompanyInstagramPage />;
}
