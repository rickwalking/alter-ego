import type { SidePanelProps } from "../types";
import { SlideChecks } from "./slide-checks";
import { TextList } from "./text-list";

/** The texts and the checks of the slide on the page. */
export function SidePanel({
  view,
  pixels,
}: Readonly<SidePanelProps>): React.ReactElement {
  return (
    <aside className="flex flex-col gap-6 overflow-y-auto border-[var(--color-neon-card-border)] bg-bg-card p-4 max-lg:min-h-0 max-lg:flex-1 max-lg:border-t lg:w-[316px] lg:shrink-0 lg:border-l lg:p-5">
      <TextList view={view} pixels={pixels} />
      <SlideChecks view={view} />
    </aside>
  );
}
