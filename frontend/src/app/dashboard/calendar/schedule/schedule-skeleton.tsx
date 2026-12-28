import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";

const FIELD_COUNT = 2;
const FIELD_HEIGHT = 40;

/** The schedule form before its posts are known: two labelled fields. */
export function ScheduleSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="schedulePosts" className="flex flex-col gap-4">
      <SkeletonRepeat count={FIELD_COUNT}>
        <div className="flex flex-col gap-2">
          <SkeletonLine height={20} width={120} />
          <NeonSkeleton height={FIELD_HEIGHT} />
        </div>
      </SkeletonRepeat>
    </LoadingRegion>
  );
}
