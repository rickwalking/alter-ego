"use client";

import Link from "next/link";
import type { MouseEvent } from "react";
import { homeSectionPath, type HomeSection } from "@/constants/home-sections";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

interface HomeSectionLinkProps {
  section: HomeSection;
  className?: string;
  children: React.ReactNode;
}

function opensElsewhere(event: MouseEvent): boolean {
  return event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
}

/**
 * A link to a homepage section, from any page. The router ignores a link to the
 * address it is already at, so on the homepage the section is also scrolled to
 * here: choosing it again after scrolling away works.
 */
export function HomeSectionLink({
  section,
  className,
  children,
}: Readonly<HomeSectionLinkProps>): React.ReactElement {
  const showSection = (event: MouseEvent): void => {
    if (
      opensElsewhere(event) ||
      window.location.pathname !== PUBLIC_ROUTE_PATHS.HOME
    ) {
      return;
    }
    document.getElementById(section)?.scrollIntoView();
  };
  return (
    <Link
      href={homeSectionPath(section)}
      className={className}
      onClick={showSection}
    >
      {children}
    </Link>
  );
}
