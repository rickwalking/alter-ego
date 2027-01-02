import { Trash2 } from "lucide-react";
import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { cn } from "@/lib/utils";
import type { DocumentDeleteButtonProps } from "./types";

/** Deletes one document; while one goes, no other can be deleted. */
export function DocumentDeleteButton({
  title,
  deleting,
  blocked,
  onDelete,
  className,
}: Readonly<DocumentDeleteButtonProps>): React.ReactElement {
  const t = useTranslations("knowledge.document");
  return (
    <button
      type="button"
      onClick={(event) => {
        event.stopPropagation();
        onDelete();
      }}
      disabled={blocked}
      aria-busy={deleting}
      className={cn(
        "shrink-0 rounded-md p-1.5 text-[var(--color-muted-foreground)] transition-colors hover:bg-[var(--color-destructive)]/10 hover:text-[var(--color-destructive)] disabled:cursor-wait disabled:opacity-60",
        className,
      )}
      aria-label={t("delete", { title })}
    >
      {deleting ? (
        <NeonSpinner size="sm" aria-hidden="true" />
      ) : (
        <Trash2 className="h-4 w-4" aria-hidden="true" />
      )}
    </button>
  );
}
