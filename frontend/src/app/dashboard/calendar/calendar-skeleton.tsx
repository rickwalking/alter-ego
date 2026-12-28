import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";
import { NEON_BORDER_SUBTLE } from "@/constants/neon";
import {
  CALENDAR_COLORS,
  type CalendarView,
} from "@/modules/editorial-operations";

const DAYS_PER_WEEK = 7;
const MONTH_CELLS = 35;
const DAY_ROWS = 3;
const DAY_ROW_GAP = 8;
const TOOLBAR_HEIGHT = 36;
const FRAME_STYLE = {
  gap: 1,
  background: CALENDAR_COLORS.cG,
  border: `1px solid ${NEON_BORDER_SUBTLE}`,
};
const CELL_STYLE = { background: CALENDAR_COLORS.card };

/** The month: a row of weekdays over five weeks of cells. */
function MonthSkeleton(): React.ReactElement {
  return (
    <div className="overflow-x-auto">
      <div
        className="grid min-w-[640px] grid-cols-7 overflow-hidden rounded-lg"
        style={FRAME_STYLE}
      >
        <SkeletonRepeat count={DAYS_PER_WEEK}>
          <div className="p-2.5" style={CELL_STYLE}>
            <SkeletonLine height={15} width={28} className="justify-center" />
          </div>
        </SkeletonRepeat>
        <SkeletonRepeat count={MONTH_CELLS}>
          <div className="min-h-[100px] p-2" style={CELL_STYLE}>
            <SkeletonLine height={20} width={16} />
          </div>
        </SkeletonRepeat>
      </div>
    </div>
  );
}

/** The week: seven columns, or seven rows on a phone. */
function WeekSkeleton(): React.ReactElement {
  return (
    <div
      className="grid grid-cols-1 overflow-hidden rounded-lg md:grid-cols-7"
      style={FRAME_STYLE}
    >
      <SkeletonRepeat count={DAYS_PER_WEEK}>
        <div className="min-h-24 p-2 md:min-h-64" style={CELL_STYLE}>
          <SkeletonLine height={20} width={64} />
        </div>
      </SkeletonRepeat>
    </div>
  );
}

/** One day: its posts under each other. */
function DaySkeleton(): React.ReactElement {
  return (
    <div
      className="flex flex-col rounded-lg p-3 md:p-4"
      style={{ ...FRAME_STYLE, ...CELL_STYLE, gap: DAY_ROW_GAP }}
    >
      <SkeletonRepeat count={DAY_ROWS}>
        <NeonSkeleton className="rounded-lg" height={64} />
      </SkeletonRepeat>
    </div>
  );
}

const SHAPES: Record<CalendarView, () => React.ReactElement> = {
  month: MonthSkeleton,
  week: WeekSkeleton,
  day: DaySkeleton,
};

/** The calendar before its posts, in the shape of the chosen view. */
export function CalendarSkeleton({
  view,
}: Readonly<{ view: CalendarView }>): React.ReactElement {
  const Shape = SHAPES[view];
  return (
    <LoadingRegion what="calendar">
      <Shape />
    </LoadingRegion>
  );
}

/** The whole calendar page on its way. */
export function CalendarPageSkeleton(): React.ReactElement {
  const t = useTranslations("workflow.calendar");
  return (
    <StudioPageLoading
      title={t("heading")}
      breadcrumb={t("heading")}
      className="p-4 md:p-7"
    >
      <NeonSkeleton className="mb-5" height={TOOLBAR_HEIGHT} />
      <CalendarSkeleton view="month" />
    </StudioPageLoading>
  );
}
