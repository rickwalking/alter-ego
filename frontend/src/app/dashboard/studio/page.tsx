import { redirect } from "next/navigation";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { isCreatedCompany } from "@/lib/deployment";
import { getStudioCompany } from "@/lib/studio-company";
import { StudioSettingsPage } from "@/modules/studio-companies";

const ASKED_AGAIN = "again";

interface StudioPageProps {
  searchParams: Promise<{ insurance?: string }>;
}

/** What the studio was set up with. Only a company created in the studio has it. */
export default async function Page({
  searchParams,
}: Readonly<StudioPageProps>): Promise<React.ReactElement> {
  if (!isCreatedCompany(await getStudioCompany())) {
    redirect(DASHBOARD_ROUTES.CREATE);
  }
  const { insurance } = await searchParams;
  return <StudioSettingsPage asksAgain={insurance === ASKED_AGAIN} />;
}
