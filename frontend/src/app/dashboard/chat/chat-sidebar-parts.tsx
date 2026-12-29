import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { LoadProblem } from "@/components/molecules/load-problem";
import {
  LoadingRegion,
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import {
  DASHBOARD_CHAT_BG_INPUT_DARK,
  DASHBOARD_CHAT_BORDER_LIGHT,
  DASHBOARD_CHAT_BORDER_SUBTLE,
  DASHBOARD_CHAT_TEXT,
  DASHBOARD_CHAT_TEXT_DIM,
} from "@/modules/editorial-operations";

const CONVERSATION_COUNT = 8;

/** The conversations before the first answer. */
export function ChatSidebarSkeleton(): React.ReactElement {
  return (
    <LoadingRegion what="conversations">
      <SkeletonRepeat count={CONVERSATION_COUNT}>
        <div className="flex items-center justify-between gap-2.5 px-3 py-2.5">
          <SkeletonLine height={20} width={150} />
          <SkeletonLine height={20} width={40} />
        </div>
      </SkeletonRepeat>
    </LoadingRegion>
  );
}

/** The sidebar's search box (the parent owns the text and the matching). */
export function ChatSidebarSearch({
  query,
  onQueryChange,
  label,
  placeholder,
}: Readonly<{
  query: string;
  onQueryChange?: (query: string) => void;
  label: string;
  placeholder: string;
}>): React.ReactElement {
  return (
    <div
      style={{
        padding: "16px",
        borderBottom: `1px solid ${DASHBOARD_CHAT_BORDER_SUBTLE}`,
      }}
    >
      <input
        type="search"
        value={query}
        onChange={(event) => onQueryChange?.(event.target.value)}
        aria-label={label}
        placeholder={placeholder}
        style={{
          width: "100%",
          padding: "8px 12px",
          borderRadius: "6px",
          border: `1px solid ${DASHBOARD_CHAT_BORDER_LIGHT}`,
          background: DASHBOARD_CHAT_BG_INPUT_DARK,
          color: DASHBOARD_CHAT_TEXT,
          fontSize: "13px",
          fontFamily: "inherit",
          outline: "none",
        }}
      />
    </div>
  );
}

/** Says no conversation matches the search (only once the search is done). */
export function ChatSidebarNoMatches({
  show,
  label,
}: Readonly<{ show: boolean; label: string }>): React.ReactElement | null {
  if (!show) return null;
  return (
    <p
      style={{
        padding: "10px 12px",
        fontSize: "12px",
        color: DASHBOARD_CHAT_TEXT_DIM,
      }}
    >
      {label}
    </p>
  );
}

/** How to read again what could not be read. */
export interface ChatSidebarRetry {
  /** What failed: a key of the `loadProblem` texts. */
  what: string;
  onRetry: () => void;
  retrying: boolean;
}

/** Says that the conversations could not be read, below the ones it has. */
export function ChatSidebarProblem({
  problem,
}: Readonly<{
  problem?: ChatSidebarRetry | null;
}>): React.ReactElement | null {
  if (!problem) return null;
  return <LoadProblem className="px-3 py-2.5" {...problem} />;
}

/** Loads the next page of conversations; hidden when there is none. */
export function ChatSidebarMore({
  onLoadMore,
  label,
  loading,
}: Readonly<{
  onLoadMore?: () => void;
  label: string;
  loading?: boolean;
}>): React.ReactElement | null {
  if (!onLoadMore) return null;
  return (
    <button
      type="button"
      onClick={onLoadMore}
      disabled={loading}
      aria-busy={loading}
      className="flex min-h-11 w-full items-center justify-center gap-2 rounded-md disabled:cursor-wait disabled:opacity-60"
      style={{
        marginTop: "8px",
        border: `1px solid ${DASHBOARD_CHAT_BORDER_LIGHT}`,
        background: "transparent",
        color: DASHBOARD_CHAT_TEXT,
        fontSize: "12px",
      }}
    >
      {loading && <NeonSpinner size="sm" aria-hidden="true" />}
      {label}
    </button>
  );
}
