"use client";

import { useLeaveGuard } from "@/modules/publishing/distribution/hooks/use-leave-guard";
import { LeaveGuardDialog } from "../leave-guard-dialog";
import type { UnsavedTextsGuardProps } from "./types";

/** Asks before a link or a step of the page drops texts that are not saved. */
export function UnsavedTextsGuard({
  dirty,
}: Readonly<UnsavedTextsGuardProps>): React.ReactElement {
  return <LeaveGuardDialog guard={useLeaveGuard(dirty)} />;
}
