import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";

/** As tall as the selects of the create form, in pixels. */
const SELECT_HEIGHT = 40;

/**
 * The place of a select while its choices are on their way. The form says so
 * once for all its selects, in `CreateFormStatus`.
 */
export function SelectSkeleton(): React.ReactElement {
  return (
    <div aria-hidden="true" aria-busy="true" data-testid="select-skeleton">
      <NeonSkeleton className="rounded-md" height={SELECT_HEIGHT} />
    </div>
  );
}

/**
 * One sentence for screen readers while any of the form's lists loads.
 * `lists` holds one "is it loading" per list.
 */
export function CreateFormStatus({
  lists,
}: Readonly<{ lists: readonly boolean[] }>): React.ReactElement {
  const t = useTranslations("studioLoading");
  return (
    <p role="status" className="sr-only">
      {lists.some(Boolean) && t("createForm")}
    </p>
  );
}
