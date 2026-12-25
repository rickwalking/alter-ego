"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { useDeployment } from "@/components/providers";
import { storedCompany } from "@/lib/company-choice";
import { useAuth } from "@/modules/identity";

const EVENT_FOCUS = "focus";
const EVENT_VISIBILITY = "visibilitychange";

/**
 * Loads the page again when the browser's choice is no longer the one the page
 * was made for: another tab chose a company, or the choice was removed. Every
 * request already follows the new choice, so the page may not stay on the old.
 * Only an administrator chooses: a company's own user has no choice to follow.
 */
function CompanyChoiceFollower(): null {
  const { company } = useDeployment();
  const { isAdmin } = useAuth();
  const pathname = usePathname();

  useEffect(() => {
    if (!isAdmin) {
      return;
    }
    const check = (): void => {
      if (
        document.visibilityState === "visible" &&
        storedCompany() !== company
      ) {
        window.location.reload();
      }
    };
    check();
    window.addEventListener(EVENT_FOCUS, check);
    document.addEventListener(EVENT_VISIBILITY, check);
    return () => {
      window.removeEventListener(EVENT_FOCUS, check);
      document.removeEventListener(EVENT_VISIBILITY, check);
    };
  }, [company, isAdmin, pathname]);

  return null;
}

/** Follows the choice on an installation that serves companies, and only there. */
export function CompanySync(): React.ReactElement | null {
  return useDeployment().switchable ? <CompanyChoiceFollower /> : null;
}
