import type { StudioAgent, StudioRole } from "@/schemas/studio-team";

/** What the studio can change about a member. */
export interface StudioAgentChange {
  role: StudioRole;
  name: string;
  wayOfWorking: string;
}

export interface StudioAgentRowProps {
  agent: StudioAgent;
}

/** What is typed in a row and not saved yet. */
export interface StudioAgentDraft {
  name: string;
  wayOfWorking: string;
}

export interface StudioAgentForm extends StudioAgentDraft {
  changed: boolean;
  saving: boolean;
  saved: boolean;
  failed: boolean;
  edit: (change: Partial<StudioAgentDraft>) => void;
  save: () => void;
}

export interface WayOfWorkingProps {
  agent: StudioAgent;
  form: StudioAgentForm;
}
