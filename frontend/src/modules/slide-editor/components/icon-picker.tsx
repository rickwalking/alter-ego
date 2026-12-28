import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import type { IconPickerProps } from "../types-points";
import { IconImage } from "./icon-image";

/** Every icon a point can have. */
export function IconPicker({
  id,
  icons,
  chosen,
  canBeNone = false,
  onChoose,
}: Readonly<IconPickerProps>): React.ReactElement {
  const t = useTranslations("slideEditor.icons");
  return (
    <div
      id={id}
      role="group"
      aria-label={t("choose")}
      className="grid max-h-56 grid-cols-6 gap-1 overflow-y-auto pb-1 mb-2"
    >
      {canBeNone ? (
        <button
          type="button"
          aria-pressed={chosen === ""}
          className={cn(
            "col-span-6 min-h-11 rounded-md border text-sm hover:bg-neon-cyan-dim",
            chosen === "" ? "border-neon-cyan" : "border-transparent",
          )}
          onClick={() => onChoose("")}
        >
          {t("none")}
        </button>
      ) : null}
      {icons.map(({ name, drawing }) => (
        <button
          key={name}
          type="button"
          aria-label={t(`names.${name}`)}
          title={t(`names.${name}`)}
          aria-pressed={name === chosen}
          className={cn(
            "flex min-h-11 items-center justify-center rounded-md border hover:bg-neon-cyan-dim",
            name === chosen
              ? "border-neon-cyan text-neon-cyan"
              : "border-transparent",
          )}
          onClick={() => onChoose(name)}
        >
          <IconImage drawing={drawing} />
        </button>
      ))}
    </div>
  );
}
