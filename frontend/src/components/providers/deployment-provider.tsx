"use client";

import { createContext, use, type ReactNode } from "react";

/** Personal unless a provider says otherwise. */
const DeploymentContext = createContext(true);

/** Tells client components whether this is the personal deployment. */
export function DeploymentProvider({
  personal,
  children,
}: Readonly<{ personal: boolean; children: ReactNode }>): React.ReactElement {
  return <DeploymentContext value={personal}>{children}</DeploymentContext>;
}

/** True on the personal deployment, false on a company's. */
export function usePersonalDeployment(): boolean {
  return use(DeploymentContext);
}
