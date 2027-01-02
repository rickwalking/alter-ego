import { NeonAppShell } from "@/components/layout/neon-app-shell";
import { CompanyInstagramNotice } from "@/modules/publishing";

/** Dashboard shell: the shared neon app shell around every dashboard page. */
export default function DashboardLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>): React.ReactElement {
  return (
    <NeonAppShell>
      <CompanyInstagramNotice />
      {children}
    </NeonAppShell>
  );
}
