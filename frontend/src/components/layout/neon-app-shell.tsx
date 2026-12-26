"use client";

import {
  NeonGridBackground,
  NeonScanlineOverlay,
} from "@/components/organisms";
import { useTranslations } from "next-intl";
import { NeonSidebar } from "@/components/organisms/neon-sidebar";
import { DASHBOARD_MENU_BUTTON_ATTRIBUTE } from "@/constants/a11y";
import { NeonIcon } from "@/components/atoms/neon-icon";
import { DASHBOARD_SIDEBAR_SECTIONS } from "@/components/organisms/constants";
import { BG_CARD, NEON_BORDER_SUBTLE, NEON_CYAN, TEXT } from "@/constants/neon";
import { useOffCanvas } from "@/lib/use-off-canvas";
import { SkipLink } from "@/components/atoms/skip-link";
import { MAIN_CONTENT_ID } from "@/constants/a11y";
import { useSignInRenewal } from "@/modules/identity";
import { CompanySync } from "./company-sync";
import { PasswordChangeGate } from "./password-change-gate";

const SIDEBAR_ID = "dashboard-sidebar";
const ICON_HAMBURGER = "M3 6h18M3 12h18M3 18h18";
const ICON_CLOSE = "M18 6 6 18M6 6l12 12";

interface NeonAppShellProps {
  children: React.ReactNode;
}

/**
 * The dashboard app shell, shared by /dashboard and /admin: the neon sidebar
 * (an off-canvas drawer below lg, with the EN/PT switch) and the main column.
 * The mobile menu trigger lives here so the shared NeonTopBar stays
 * presentational; it and the backdrop are hidden from lg up. The sidebar
 * is a root-level sibling of the backdrop, not inside the z-1 content stacking
 * context, so its z-40 sits above the z-30 backdrop. The content column needs
 * ``min-w-0``: a flex item defaults to ``min-width: auto`` and would grow to its
 * widest child, making inner ``overflow-x-auto`` regions widen the page instead
 * of scrolling. A user who must change an admin-issued password only sees the
 * change-password page (see `PasswordChangeGate`). Using any of these pages keeps
 * the person signed in (see `useSignInRenewal`).
 */
export function NeonAppShell({
  children,
}: Readonly<NeonAppShellProps>): React.ReactElement {
  const t = useTranslations("common.nav");
  const { open, toggle, close } = useOffCanvas();
  useSignInRenewal();

  return (
    <>
      <CompanySync />
      <SkipLink />
      <NeonGridBackground />
      <NeonScanlineOverlay />

      <button
        type="button"
        {...{ [DASHBOARD_MENU_BUTTON_ATTRIBUTE]: "" }}
        onClick={toggle}
        aria-label={open ? t("closeMenu") : t("openMenu")}
        aria-expanded={open}
        aria-controls={SIDEBAR_ID}
        className="fixed left-2 top-2 z-50 flex h-11 w-11 items-center justify-center rounded-md lg:hidden"
        style={{
          background: BG_CARD,
          border: `1px solid ${NEON_BORDER_SUBTLE}`,
          color: NEON_CYAN,
        }}
      >
        <NeonIcon path={open ? ICON_CLOSE : ICON_HAMBURGER} />
      </button>

      {open && (
        <button
          type="button"
          aria-label={t("closeMenu")}
          tabIndex={-1}
          onClick={close}
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
        />
      )}

      <NeonSidebar
        sections={DASHBOARD_SIDEBAR_SECTIONS}
        showUserFooter
        open={open}
        id={SIDEBAR_ID}
      />

      <div
        className="min-h-full flex flex-col"
        style={{
          color: TEXT,
          fontFamily: "Inter, system-ui, sans-serif",
          position: "relative",
          zIndex: 1,
        }}
      >
        <div className="flex min-h-screen">
          <div className="flex min-w-0 flex-1 flex-col min-h-screen lg:ml-[240px]">
            <main
              id={MAIN_CONTENT_ID}
              tabIndex={-1}
              className="flex-1 flex flex-col"
            >
              <PasswordChangeGate>{children}</PasswordChangeGate>
            </main>
          </div>
        </div>
      </div>
    </>
  );
}
