"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTranslations } from "next-intl";
import { NeonIcon } from "@/components/atoms/neon-icon";
import { NeonBadge } from "@/components/atoms/neon-badge";
import { LinkPending } from "@/components/molecules/link-pending";
import { NeonLogoMark } from "@/components/atoms/neon-logo-mark";
import {
  NEON_CYAN,
  NEON_CYAN_DIM,
  NEON_MAGENTA,
  NEON_MAGENTA_DIM,
  TEXT,
  NEON_SIDEBAR_LOGO_SHADOW,
  NEON_BORDER_SUBTLE,
  TEXT_DIM,
  TEXT_MUTED,
} from "@/constants/neon";
import { usePersonalDeployment, type Deployment } from "@/components/providers";
import { cn } from "@/lib/utils";
import { isCompanyPage, isServedCompanyPage } from "@/lib/company-routes";
import { isCreatedCompany } from "@/lib/deployment";
import { useBusinessProfile } from "@/modules/business-profile";
import type { SidebarSection } from "@/schemas/neon-sidebar";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";

/** Below lg the menu button lies over the start of the open menu. */
const CLEAR_OF_MENU_BUTTON = "max-lg:pl-16";
const CREATE_WORKSPACE_PREFIX = `${DASHBOARD_ROUTES.CREATE}/`;

/**
 * A sidebar item is active on its own page; the Workflow Board item is also
 * active inside a carousel workspace (`/dashboard/create/<id>`), but not on
 * the create wizard page itself.
 */
export function isActiveSidebarItem(pathname: string, href: string): boolean {
  if (pathname === href) return true;
  return (
    href === DASHBOARD_ROUTES.WORKFLOW &&
    pathname.startsWith(CREATE_WORKSPACE_PREFIX)
  );
}

/** The brand of the deployment: the personal studio, or the company's name. */
export function SidebarBrand(): React.ReactElement {
  return usePersonalDeployment() ? <PersonalBrand /> : <CompanyBrand />;
}

/** The company's name, or "Studio" until (or unless) its profile loads. */
function CompanyBrand(): React.ReactElement {
  const tCommon = useTranslations("common");
  const { data: profile } = useBusinessProfile();
  return (
    <div
      className={cn("flex h-14 items-center px-5", CLEAR_OF_MENU_BUTTON)}
      style={{ borderBottom: `1px solid ${NEON_BORDER_SUBTLE}` }}
    >
      <strong className="truncate text-base" style={{ color: TEXT }}>
        {profile?.display_name ?? tCommon("appName")}
      </strong>
    </div>
  );
}

/** Logo mark and product name. */
function PersonalBrand(): React.ReactElement {
  return (
    <div
      className={cn("flex h-14 items-center px-5", CLEAR_OF_MENU_BUTTON)}
      style={{ borderBottom: `1px solid ${NEON_BORDER_SUBTLE}` }}
    >
      <NeonLogoMark boxShadow={NEON_SIDEBAR_LOGO_SHADOW} />
      <div style={{ marginLeft: "12px" }}>
        <div style={{ fontSize: "16px", fontWeight: 700, color: TEXT }}>
          Alter Ego
        </div>
        <div
          style={{
            fontFamily: "var(--font-code)",
            fontSize: "9px",
            color: TEXT_DIM,
            letterSpacing: "0.1em",
            textTransform: "uppercase",
          }}
        >
          v2.0 · Neon Shell
        </div>
      </div>
    </div>
  );
}

/** The items a company of the personal installation has a page for. */
export function servedCompanySections(
  sections: SidebarSection[],
  company: string,
): SidebarSection[] {
  const created = isCreatedCompany(company);
  return sections.map((section) => ({
    ...section,
    items: section.items
      .filter(
        (item) =>
          isServedCompanyPage(item.href) && (!item.onlyCreated || created),
      )
      .map((item) => ({ ...item, onlyCreated: false, onlyCompany: false })),
  }));
}

/**
 * Sections with the items the viewer may open: admin-only items need an admin,
 * and a company deployment has no chat or blog.
 */
export function visibleSidebarSections(
  sections: SidebarSection[],
  isAdmin: boolean,
  personal = true,
): SidebarSection[] {
  return sections
    .map((section) => ({
      ...section,
      items: section.items.filter(
        (item) =>
          !item.onlyCreated &&
          !item.onlyCompany &&
          (!item.access || isAdmin) &&
          (personal || isCompanyPage(item.href)),
      ),
    }))
    .filter((section) => section.items.length > 0);
}

/** What the menu shows on these screens; a served company has its own few pages. */
export function sidebarSectionsFor(
  { personal, company }: Pick<Deployment, "personal" | "company">,
  sections: SidebarSection[],
  isAdmin: boolean,
): SidebarSection[] {
  return company === null
    ? visibleSidebarSections(sections, isAdmin, personal)
    : visibleSidebarSections(servedCompanySections(sections, company), isAdmin);
}

/**
 * The section groups and their links, highlighting the current page.
 *
 * Nav links get a 44px+ touch target on coarse pointers and stay compact on
 * fine pointers to keep desktop density.
 */
export function SidebarNav({
  sections,
}: Readonly<{
  sections: SidebarSection[];
}>): React.ReactElement {
  const pathname = usePathname();
  const t = useTranslations("common.sidebar");
  return (
    <nav
      style={{
        flex: 1,
        minHeight: 0,
        overflowY: "auto",
        padding: "12px",
        display: "flex",
        flexDirection: "column",
        gap: "4px",
      }}
    >
      {sections.map((group) => (
        <div key={group.sectionKey}>
          <div
            style={{
              fontFamily: "var(--font-code)",
              fontSize: "9px",
              textTransform: "uppercase",
              letterSpacing: "0.15em",
              color: TEXT_DIM,
              padding: "12px 12px 8px",
            }}
          >
            {t(group.sectionKey)}
          </div>
          {group.items.map((item) => {
            const isActive = isActiveSidebarItem(pathname, item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className="flex items-center gap-3 rounded-md px-3 py-2.5 [@media(pointer:coarse)]:min-h-11"
                style={{
                  color: isActive ? NEON_CYAN : TEXT_MUTED,
                  textDecoration: "none",
                  fontSize: "13px",
                  fontWeight: isActive ? 600 : 500,
                  transition: "all 0.15s",
                  background: isActive ? NEON_CYAN_DIM : "transparent",
                }}
              >
                <NeonIcon path={item.icon} />
                <span style={{ flex: 1 }}>{t(item.labelKey)}</span>
                <LinkPending />
                {item.badge && (
                  <NeonBadge
                    variant="magenta"
                    size="sm"
                    style={{
                      fontFamily: "var(--font-code)",
                      background: NEON_MAGENTA_DIM,
                      color: NEON_MAGENTA,
                    }}
                  >
                    {item.badge}
                  </NeonBadge>
                )}
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );
}
