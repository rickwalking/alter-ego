import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { COMPANY_CREATE_GRID_CLASS } from "./company-create-grid";

const FIELD_HEIGHT = 74;
const FORMAT_HEIGHT = 72;
const FORMAT_COUNT = 2;
const FACT_COUNT = 4;

/** A text field with its label and hint. */
function FieldShape(): React.ReactElement {
  return (
    <div className="flex flex-col gap-2">
      <SkeletonLine height={20} width={120} />
      <NeonSkeleton className="rounded-md" height={FIELD_HEIGHT} />
      <SkeletonLine height={20} width="70%" />
    </div>
  );
}

/** The company's form and its reference deck, before the profile is known. */
export function CompanyCreateSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="createForm">
      <div className={COMPANY_CREATE_GRID_CLASS}>
        <div className="flex flex-col gap-8">
          <FieldShape />
          <div className="flex flex-col gap-2">
            <SkeletonLine height={20} width={120} />
            <SkeletonRepeat count={FORMAT_COUNT}>
              <NeonSkeleton className="rounded-md" height={FORMAT_HEIGHT} />
            </SkeletonRepeat>
          </div>
          <FieldShape />
          <div className="flex flex-col gap-3">
            <SkeletonRepeat count={FACT_COUNT}>
              <SkeletonLine height={20} width="90%" />
            </SkeletonRepeat>
          </div>
          <NeonSkeleton className="rounded-md" height={48} width={180} />
        </div>
        <NeonSkeleton className="aspect-[4/5] h-auto max-w-[400px]" />
      </div>
    </LoadingRegion>
  );
}
