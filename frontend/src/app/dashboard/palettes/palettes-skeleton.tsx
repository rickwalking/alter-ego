import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonCard } from "@/components/molecules/neon-card";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { PALETTE_GRID_CLASS } from "./constants";

const SWATCH_HEIGHT = 72;
const CUSTOM_COUNT = 3;
const ROOT_COUNT = 6;
const ACTION_COUNT = 2;

interface SectionProps {
  cards: number;
  /** The owner's own palettes have buttons under them. */
  editable?: boolean;
}

/** A section title and its palette cards. */
function PaletteSection({
  cards,
  editable,
}: Readonly<SectionProps>): React.ReactElement {
  return (
    <div className="flex flex-col gap-3">
      <SkeletonLine height={16} width={120} />
      <div className={PALETTE_GRID_CLASS}>
        <SkeletonRepeat count={cards}>
          <NeonCard padding="md" className="flex flex-col gap-3">
            <NeonSkeleton className="rounded-lg" height={SWATCH_HEIGHT} />
            <div className="flex items-center justify-between gap-2">
              <SkeletonLine height={20} width={96} />
              <NeonSkeleton className="rounded-full" height={20} width={48} />
            </div>
            {editable && (
              <div className="flex justify-end gap-2 pt-1">
                <SkeletonRepeat count={ACTION_COUNT}>
                  <NeonSkeleton height={32} width={72} />
                </SkeletonRepeat>
              </div>
            )}
          </NeonCard>
        </SkeletonRepeat>
      </div>
    </div>
  );
}

/** The owner's palettes and the studio's own, before they are known. */
export function PalettesSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="palettes" className="flex flex-col gap-8">
      <PaletteSection cards={CUSTOM_COUNT} editable />
      <PaletteSection cards={ROOT_COUNT} />
    </LoadingRegion>
  );
}
