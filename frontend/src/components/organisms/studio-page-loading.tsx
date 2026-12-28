import type { ReactNode } from "react";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";

export interface StudioPageLoadingProps {
  title: string;
  breadcrumb: string;
  /** The box around the content, as on the real page. */
  className?: string;
  children: ReactNode;
}

/** A studio page on its way: its real top bar over the shapes of its content. */
export function StudioPageLoading({
  title,
  breadcrumb,
  className,
  children,
}: Readonly<StudioPageLoadingProps>): React.ReactElement {
  return (
    <div className="relative flex-1">
      <NeonTopBar title={title} breadcrumb={[{ label: breadcrumb }]} />
      <div className={className}>{children}</div>
    </div>
  );
}
