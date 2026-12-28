import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonCard } from "@/components/molecules/neon-card";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";

/** Cards per open column; the other phases start as narrow rails. */
const CARDS_PER_COLUMN = [3, 2, 1] as const;
const RAIL_COUNT = 5;
const RAIL_HEIGHT = 180;
const TOOLBAR_HEIGHT = 40;

/** One board card: its title, two lines of topic and its state. */
function CardSkeleton(): React.ReactElement {
  return (
    <NeonCard padding="sm">
      <SkeletonLine height={20} width="80%" className="mb-1" />
      <SkeletonLine height={16} width="100%" />
      <SkeletonLine height={16} width="60%" className="mb-2" />
      <NeonSkeleton className="rounded-full" height={20} width={88} />
    </NeonCard>
  );
}

/** The board before its carousels: a few open columns, then the rails. */
export function BoardSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="board" className="flex min-h-0 flex-1 gap-4 pb-2">
      {CARDS_PER_COLUMN.map((cards) => (
        <div
          key={cards}
          className="flex min-w-[232px] max-w-[320px] flex-1 basis-0 flex-col gap-3 overflow-hidden"
        >
          <div className="flex items-center justify-between px-1">
            <SkeletonLine height={24} width={96} />
            <NeonSkeleton className="rounded-full" height={20} width={28} />
          </div>
          <SkeletonRepeat count={cards}>
            <CardSkeleton />
          </SkeletonRepeat>
        </div>
      ))}
      <SkeletonRepeat count={RAIL_COUNT}>
        <NeonSkeleton className="w-11 shrink-0" height={RAIL_HEIGHT} />
      </SkeletonRepeat>
    </LoadingRegion>
  );
}

/** The whole board page on its way: its top bar, its toolbar and the board. */
export function BoardPageSkeleton(): React.ReactElement {
  const t = useTranslations("workflow.board");
  return (
    <StudioPageLoading
      title={t("title")}
      breadcrumb={t("breadcrumb")}
      className="flex h-[calc(100dvh-3.5rem)] flex-col gap-4 overflow-hidden p-6"
    >
      <NeonSkeleton className="shrink-0" height={TOOLBAR_HEIGHT} />
      <BoardSkeleton />
    </StudioPageLoading>
  );
}
