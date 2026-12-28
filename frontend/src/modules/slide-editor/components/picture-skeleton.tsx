import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { PICTURE_GRID } from "../look-constants";
import type { PictureSkeletonProps } from "../types-picture";

const WAITING = Array.from({ length: 12 }, (_, at) => at);

/** Empty pictures in the places where the real ones will come. */
export function PictureSkeleton({
  label,
}: Readonly<PictureSkeletonProps>): React.ReactElement {
  return (
    <div role="status">
      <span className="sr-only">{label}</span>
      <div className={PICTURE_GRID}>
        {WAITING.map((at) => (
          <NeonSkeleton
            key={at}
            variant="rectangular"
            height="auto"
            className="aspect-[4/5] motion-reduce:animate-none"
          />
        ))}
      </div>
    </div>
  );
}
