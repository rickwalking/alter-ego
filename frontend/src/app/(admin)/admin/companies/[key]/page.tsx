import { CompanyLimitsPage } from "@/modules/studio-companies";

/** What one company, or all of them together, may use. */
export default async function Page({
  params,
}: Readonly<{
  params: Promise<{ key: string }>;
}>): Promise<React.ReactElement> {
  const { key } = await params;
  return <CompanyLimitsPage companyKey={key} />;
}
