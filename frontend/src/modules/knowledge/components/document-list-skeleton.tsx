import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonCard } from "@/components/molecules/neon-card";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import type { DocumentListSkeletonProps } from "./types";

const CARD_COUNT = 6;
const BUTTON_COUNT = 3;
const TAB_COUNT = 2;
const SOURCE_COUNT = 4;

/** The two tabs over the list. */
function TabsShape(): React.ReactElement {
  return (
    <div className="mb-4 flex h-11 items-center gap-6 border-b border-[var(--color-border)]">
      <SkeletonRepeat count={TAB_COUNT}>
        <SkeletonLine height={24} width={120} />
      </SkeletonRepeat>
    </div>
  );
}

/** One document: its icon, name, date, state and button. */
function CardShape(): React.ReactElement {
  return (
    <NeonCard className="flex flex-col gap-3">
      <div className="flex items-start gap-3">
        <NeonSkeleton className="shrink-0 rounded-lg" height={40} width={40} />
        <div className="min-w-0 flex-1">
          <SkeletonLine height={28} width="75%" />
          <SkeletonLine height={20} width="50%" />
        </div>
      </div>
      <div className="flex gap-2">
        <NeonSkeleton height={22} width={72} />
        <NeonSkeleton height={22} width={72} />
      </div>
      <NeonSkeleton className="rounded-md" height={28} width={104} />
    </NeonCard>
  );
}

/** The documents before the first answer: the search row and the cards. */
export function DocumentListSkeleton({
  withTabs = false,
}: Readonly<DocumentListSkeletonProps>): React.ReactElement {
  return (
    <LoadingRegion what="documents">
      {withTabs && <TabsShape />}
      <div className="flex flex-wrap items-center gap-4">
        <NeonSkeleton
          className="min-w-[12rem] flex-1 rounded-md"
          height={40}
          width="auto"
        />
        <SkeletonRepeat count={BUTTON_COUNT}>
          <NeonSkeleton className="rounded-md" height={40} width={136} />
        </SkeletonRepeat>
      </div>
      <div className="mt-6 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <SkeletonRepeat count={CARD_COUNT}>
          <CardShape />
        </SkeletonRepeat>
      </div>
    </LoadingRegion>
  );
}

/** The sources of the carousels before the first answer. */
export function CarouselSourcesSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="sources" className="flex flex-col gap-3">
      <SkeletonLine className="mb-1" height={34} width={260} />
      <SkeletonRepeat count={SOURCE_COUNT}>
        <div className="flex flex-col gap-1 rounded-lg border border-[var(--color-border)] p-4">
          <SkeletonLine height={24} width="55%" />
          <SkeletonLine height={20} width="70%" />
          <SkeletonLine height={20} width="35%" />
        </div>
      </SkeletonRepeat>
    </LoadingRegion>
  );
}
