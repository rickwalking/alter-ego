import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { BG_CARD, NEON_CARD_BORDER } from "@/constants/neon";

const CARD_COUNT = 4;
const FEATURED_HEIGHT = 240;
const COVER_HEIGHT = 160;
const ACTION_COUNT = 3;

/** What every post card ends with: its buttons, then date and numbers. */
function CardFoot(): React.ReactElement {
  return (
    <>
      <div className="mt-3 flex gap-2">
        <SkeletonRepeat count={ACTION_COUNT}>
          <NeonSkeleton height={32} width={64} />
        </SkeletonRepeat>
      </div>
      <div className="mt-3 flex justify-between pt-3">
        <SkeletonLine height={15} width={72} />
        <SkeletonLine height={15} width={56} />
      </div>
    </>
  );
}

/** The post list before it is known: the featured post, then the cards. */
export function BlogPostsSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="posts" className="grid gap-4">
      <div className="grid grid-cols-1 md:grid-cols-2">
        <NeonSkeleton className="rounded-none" height={FEATURED_HEIGHT} />
        <div className="flex flex-col justify-center p-6">
          <NeonSkeleton className="mb-2.5" height={20} width={120} />
          <SkeletonLine height={28} width="80%" className="mb-2" />
          <SkeletonLine height={21} width="100%" />
          <SkeletonLine height={21} width="60%" />
          <CardFoot />
        </div>
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <SkeletonRepeat count={CARD_COUNT}>
          <div
            className="rounded p-4"
            style={{
              background: BG_CARD,
              border: `1px solid ${NEON_CARD_BORDER}`,
            }}
          >
            <NeonSkeleton className="mb-4 rounded-none" height={COVER_HEIGHT} />
            <NeonSkeleton height={20} width={80} />
            <SkeletonLine height={21} width="75%" className="mb-1.5" />
            <SkeletonLine height={20} width="100%" />
            <SkeletonLine height={20} width="50%" />
            <CardFoot />
          </div>
        </SkeletonRepeat>
      </div>
    </LoadingRegion>
  );
}
