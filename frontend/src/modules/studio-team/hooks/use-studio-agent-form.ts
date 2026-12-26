import { useState } from "react";
import type { StudioAgent } from "@/schemas/studio-team";
import type { StudioAgentDraft, StudioAgentForm } from "../types";
import { useChangeStudioAgent } from "./use-studio-team";

/** An emptied name goes back to the default one. */
function toSave(draft: StudioAgentDraft, agent: StudioAgent): StudioAgentDraft {
  return {
    name: draft.name.trim() || agent.default_name,
    wayOfWorking: draft.wayOfWorking.trim(),
  };
}

/** What is typed about one member, kept until it is saved. */
export function useStudioAgentForm(agent: StudioAgent): StudioAgentForm {
  const change = useChangeStudioAgent();
  const [draft, setDraft] = useState<StudioAgentDraft | null>(null);
  const stored = { name: agent.name, wayOfWorking: agent.way_of_working };
  const shown = draft ?? stored;
  const next = toSave(shown, agent);
  const changed =
    next.name !== stored.name || next.wayOfWorking !== stored.wayOfWorking;

  return {
    ...shown,
    changed,
    saving: change.isPending,
    saved: change.isSuccess && draft === null,
    failed: change.isError,
    edit: (part) => setDraft({ ...shown, ...part }),
    save: () => {
      change.mutate(
        { role: agent.role, ...next },
        { onSuccess: () => setDraft(null) },
      );
    },
  };
}
