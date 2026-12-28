import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";

const ROW_COUNT = 4;

/** The queue before it is known: its title, then the waiting themes. */
export function QueueSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="queue" className="mb-6 flex flex-col gap-3">
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1">
          <SkeletonLine height={24} width={160} />
          <SkeletonLine height={16} width="60%" />
        </div>
        <NeonSkeleton className="shrink-0" height={32} width={120} />
      </div>
      <SkeletonLine height={20} width={96} />
      <SkeletonRepeat count={ROW_COUNT}>
        <div className="flex items-center justify-between gap-3 rounded-md border border-white/10 p-3">
          <div className="min-w-0 flex-1">
            <SkeletonLine height={20} width="55%" />
            <SkeletonLine height={16} width="35%" />
          </div>
          <NeonSkeleton className="shrink-0" height={32} width={88} />
        </div>
      </SkeletonRepeat>
    </LoadingRegion>
  );
}
