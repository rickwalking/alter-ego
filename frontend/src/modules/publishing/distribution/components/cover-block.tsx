import { TEXT_DIM } from "@/constants/neon";
import type { CoverBlockProps } from "./types";

/** One titled block of the cover step, set apart from the one above it. */
export function CoverBlock({
  title,
  description,
  children,
}: Readonly<CoverBlockProps>): React.ReactElement {
  return (
    <div className="mt-4 border-t border-white/10 pt-3">
      <h4 className="mb-1 text-xs font-semibold">{title}</h4>
      <p className="mb-3 text-xs" style={{ color: TEXT_DIM }}>
        {description}
      </p>
      {children}
    </div>
  );
}
