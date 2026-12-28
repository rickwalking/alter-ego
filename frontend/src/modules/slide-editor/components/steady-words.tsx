import { cn } from "@/lib/utils";
import type { SteadyWordsProps } from "../types-work";

/**
 * Words that change, in a place as wide as the longest of `all`, so that nothing beside
 * them moves. The longest ones are drawn from an attribute: they are no text of the page.
 */
export function SteadyWords({
  all,
  className,
  children,
}: Readonly<SteadyWordsProps>): React.ReactElement {
  return (
    <span className={cn("grid min-w-0", className)}>
      <span className="col-start-1 row-start-1 min-w-0 lg:truncate">
        {children}
      </span>
      {all.map((words) => (
        <span
          key={words}
          aria-hidden="true"
          data-word={words}
          className="invisible col-start-1 row-start-1 h-0 overflow-hidden before:content-[attr(data-word)] lg:whitespace-nowrap"
        />
      ))}
    </span>
  );
}
