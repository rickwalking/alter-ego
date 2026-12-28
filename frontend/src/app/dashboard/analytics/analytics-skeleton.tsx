import { StatCardsSkeleton } from "@/app/dashboard/dashboard-skeletons";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonCard } from "@/components/molecules/neon-card";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";

const CHANNEL_BUTTONS = 3;
const WEEK_ROWS = 8;

/** The analytics page before its numbers: the totals and the weekly chart. */
export function AnalyticsSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="analytics" className="px-8 py-8">
      <SkeletonLine height={24} width={320} className="mb-8" />
      <div className="mb-8">
        <StatCardsSkeleton />
      </div>
      <NeonCard padding="md" className="mb-8">
        <SkeletonLine height={16} width={200} />
        <SkeletonLine height={16} width={260} className="mt-2.5 mb-4" />
        <div className="mb-4 flex flex-wrap gap-2">
          <SkeletonRepeat count={CHANNEL_BUTTONS}>
            <NeonSkeleton height={26} width={72} />
          </SkeletonRepeat>
        </div>
        <div className="flex flex-col gap-2">
          <SkeletonRepeat count={WEEK_ROWS}>
            <div className="flex items-center gap-3">
              <SkeletonLine height={20} width={96} />
              <NeonSkeleton className="flex-1" height={16} />
            </div>
          </SkeletonRepeat>
        </div>
      </NeonCard>
    </LoadingRegion>
  );
}
