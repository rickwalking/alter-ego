import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";

const SECTION_COUNT = 2;
const PANEL_COUNT = 3;
const FIELD_HEIGHT = 40;
const EXCERPT_HEIGHT = 96;
const SECTION_HEIGHT = 280;
const PANEL_HEIGHT = 160;

/** The post editor on its way: the fields and sections, and the side panels. */
export function BlogEditorSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="post" className="container mx-auto px-4 py-8">
      <div className="mb-6 flex items-center justify-between gap-4">
        <SkeletonLine height={32} width={200} className="min-w-0" />
        <div className="flex gap-2">
          <NeonSkeleton height={FIELD_HEIGHT} width={88} />
          <NeonSkeleton height={FIELD_HEIGHT} width={88} />
        </div>
      </div>
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="flex flex-col gap-4 lg:col-span-2">
          <SkeletonLine height={16} width={64} />
          <NeonSkeleton height={FIELD_HEIGHT} />
          <SkeletonLine height={16} width={64} />
          <NeonSkeleton height={EXCERPT_HEIGHT} />
          <SkeletonRepeat count={SECTION_COUNT}>
            <NeonSkeleton height={SECTION_HEIGHT} />
          </SkeletonRepeat>
        </div>
        <div className="flex flex-col gap-4">
          <SkeletonRepeat count={PANEL_COUNT}>
            <NeonSkeleton height={PANEL_HEIGHT} />
          </SkeletonRepeat>
        </div>
      </div>
    </LoadingRegion>
  );
}
