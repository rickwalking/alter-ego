import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { BG_CARD, NEON_CARD_BORDER } from "@/constants/neon";

const PANEL_COUNT = 2;
const CRITERIA_COUNT = 4;
const ACTION_COUNT = 2;
const SCORE_COUNT = 3;

/** One criterion: its name and rule, then its three scores. */
function CriterionSkeleton(): React.ReactElement {
  return (
    <div className="flex flex-col gap-2 py-3 sm:grid sm:grid-cols-[2fr_1fr_1fr_1fr] sm:items-center">
      <div>
        <SkeletonLine height={20} width="60%" />
        <SkeletonLine height={16} width="40%" />
      </div>
      <SkeletonRepeat count={SCORE_COUNT}>
        <NeonSkeleton className="sm:mx-auto" height={22} width={72} />
      </SkeletonRepeat>
    </div>
  );
}

/** The rubric cards before they are known: a header and its criteria. */
export function RubricsSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="rubrics">
      <SkeletonRepeat count={PANEL_COUNT}>
        <div
          className="mb-4 overflow-hidden rounded-lg"
          style={{
            background: BG_CARD,
            border: `1px solid ${NEON_CARD_BORDER}`,
          }}
        >
          <div className="flex items-center justify-between gap-4 px-5 py-4">
            <div className="flex-1">
              <SkeletonLine height={24} width={200} />
              <SkeletonLine height={20} width={120} className="mt-2" />
            </div>
            <div className="flex gap-2">
              <SkeletonRepeat count={ACTION_COUNT}>
                <NeonSkeleton height={44} width={64} />
              </SkeletonRepeat>
            </div>
          </div>
          <div className="px-5">
            <SkeletonRepeat count={CRITERIA_COUNT}>
              <CriterionSkeleton />
            </SkeletonRepeat>
          </div>
        </div>
      </SkeletonRepeat>
    </LoadingRegion>
  );
}
