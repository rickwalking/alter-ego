import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";

const USER_COUNT = 5;
const COLUMN_COUNT = 6;
const ACTION_COUNT = 3;

/** One user: a stacked card on a phone, a table row from tablet width up. */
function UserRowSkeleton(): React.ReactElement {
  return (
    <div className="mb-3 rounded-lg border border-[var(--color-neon-card-border)] bg-bg-card p-4 md:mb-0 md:grid md:grid-cols-[1fr_1.5fr_0.7fr_0.7fr_0.8fr_2fr] md:items-center md:gap-8 md:rounded-none md:border-0 md:border-t md:py-3">
      <SkeletonLine height={24} width="80%" />
      <SkeletonLine height={20} width="90%" />
      <SkeletonLine height={24} width={64} />
      <SkeletonLine height={20} width={48} className="hidden md:flex" />
      <SkeletonLine height={20} width={72} className="hidden md:flex" />
      <div className="mt-3 flex gap-1 md:mt-0 md:justify-end">
        <SkeletonRepeat count={ACTION_COUNT}>
          <NeonSkeleton height={44} width={72} />
        </SkeletonRepeat>
      </div>
    </div>
  );
}

/** The user list before it is known: its headings and its rows. */
export function UsersSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="users">
      <div className="overflow-hidden md:rounded-lg md:border md:border-[var(--color-neon-card-border)] md:bg-bg-card">
        <div className="hidden px-4 py-3 md:grid md:grid-cols-[1fr_1.5fr_0.7fr_0.7fr_0.8fr_2fr] md:gap-8">
          <SkeletonRepeat count={COLUMN_COUNT}>
            <SkeletonLine height={16} width={56} />
          </SkeletonRepeat>
        </div>
        <SkeletonRepeat count={USER_COUNT}>
          <UserRowSkeleton />
        </SkeletonRepeat>
      </div>
    </LoadingRegion>
  );
}
