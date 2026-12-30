"use client";

import { createContext, use, useMemo, type ReactNode } from "react";
import { DEFAULT_APPEARANCE, type Appearance } from "@/constants/theme";

/** What the screens below a provider belong to. */
export interface Deployment {
  /** The personal site and studio, not a company's. */
  personal: boolean;
  /** The served company, or null for the installation's own profile. */
  company: string | null;
  /** Whether the installation serves companies to choose from. */
  switchable: boolean;
  /** The appearance the server sent the page with. */
  appearance: Appearance;
}

/** Personal unless a provider says otherwise. */
const DeploymentContext = createContext<Deployment>({
  personal: true,
  company: null,
  switchable: false,
  appearance: DEFAULT_APPEARANCE,
});

/** Tells client components whose screens these are. */
export function DeploymentProvider({
  personal,
  company = null,
  switchable = false,
  appearance = DEFAULT_APPEARANCE,
  children,
}: Readonly<
  Partial<Deployment> & Pick<Deployment, "personal"> & { children: ReactNode }
>): React.ReactElement {
  const value = useMemo(
    () => ({ personal, company, switchable, appearance }),
    [personal, company, switchable, appearance],
  );
  return <DeploymentContext value={value}>{children}</DeploymentContext>;
}

/** Whose screens these are. */
export function useDeployment(): Deployment {
  return use(DeploymentContext);
}

/** True in the personal studio, false in a company's. */
export function usePersonalDeployment(): boolean {
  return useDeployment().personal;
}
