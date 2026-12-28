import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { ROLE_PORTRAITS } from "../constants";

const FACE_SIZE = 48;
const MEMBER_COUNT = Object.keys(ROLE_PORTRAITS).length;

/** One row for each member, before their names are known. */
export function StudioTeamSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="team" className="mt-2">
      <SkeletonRepeat count={MEMBER_COUNT}>
        <div className="flex flex-col gap-2 py-3">
          <div className="flex items-center gap-3">
            <NeonSkeleton
              className="shrink-0 rounded-full"
              height={FACE_SIZE}
              width={FACE_SIZE}
            />
            <div className="min-w-0 flex-1 px-1">
              <SkeletonLine height={32} width="60%" />
              <SkeletonLine height={16} width="35%" />
            </div>
          </div>
          <SkeletonLine height={16} width="45%" />
        </div>
      </SkeletonRepeat>
    </LoadingRegion>
  );
}

/** The words and the switch of the autopilot, before its state is known. */
export function AutopilotSkeleton({
  lines,
}: Readonly<{ lines: number }>): React.ReactElement {
  return (
    <LoadingRegion what="autopilot">
      <div className="flex items-start gap-4">
        <div className="min-w-0 flex-1">
          <SkeletonRepeat count={lines}>
            <SkeletonLine height={20} width="90%" />
          </SkeletonRepeat>
        </div>
        <NeonSkeleton
          className="shrink-0 rounded-full"
          height={30}
          width={52}
        />
      </div>
    </LoadingRegion>
  );
}
