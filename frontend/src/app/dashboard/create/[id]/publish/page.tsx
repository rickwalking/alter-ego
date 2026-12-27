import { redirect } from "next/navigation";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";

interface OldPublishPageProps {
  params: Promise<{ id: string }>;
}

/** The address publishing had while it was a page of its own. */
export default async function OldPublishPage({
  params,
}: Readonly<OldPublishPageProps>): Promise<never> {
  const { id } = await params;
  redirect(DASHBOARD_ROUTES.CREATE_REVIEW(id));
}
