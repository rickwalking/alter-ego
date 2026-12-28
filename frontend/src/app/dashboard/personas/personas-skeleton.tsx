import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonCard } from "@/components/molecules/neon-card";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { PERSONA_GRID_CLASS } from "./constants";

const CARD_COUNT = 4;
const CHIP_WIDTHS = [64, 88, 56] as const;
const ACTION_COUNT = 2;

/** The persona cards before they are known. */
export function PersonasSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="personas" className={PERSONA_GRID_CLASS}>
      <SkeletonRepeat count={CARD_COUNT}>
        <NeonCard padding="md" className="flex flex-col">
          <div className="mb-3 flex items-start gap-4">
            <NeonSkeleton className="h-12 w-12 shrink-0 rounded-full" />
            <div className="min-w-0 flex-1">
              <SkeletonLine height={24} width="80%" />
              <SkeletonLine height={16} width="50%" />
            </div>
          </div>
          <SkeletonLine height={20} width="100%" />
          <SkeletonLine height={20} width="70%" className="mb-3" />
          <div className="flex flex-wrap gap-1.5">
            {CHIP_WIDTHS.map((width) => (
              <NeonSkeleton
                key={width}
                className="rounded-full"
                height={24}
                width={width}
              />
            ))}
          </div>
          <div className="flex justify-end gap-1 pt-3">
            <SkeletonRepeat count={ACTION_COUNT}>
              <NeonSkeleton height={44} width={60} />
            </SkeletonRepeat>
          </div>
        </NeonCard>
      </SkeletonRepeat>
    </LoadingRegion>
  );
}
