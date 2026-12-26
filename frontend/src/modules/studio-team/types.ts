import type { StudioAgent, StudioRole } from "@/schemas/studio-team";

/** What the studio can change about a member. */
export interface StudioAgentChange {
  role: StudioRole;
  name: string;
  wayOfWorking: string;
}

export interface StudioAgentRowProps {
  agent: StudioAgent;
  /** Shown below the name. */
  children?: React.ReactNode;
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

/** The carousel whose autopilot is shown, and the step it is at now. */
export interface AutopilotCarousel {
  id: string;
  /** Changes with every step, so the state is read again. */
  step: string;
}

export interface StudioTeamCardProps {
  carousel?: AutopilotCarousel;
}

export interface CarouselAutopilotSwitchProps {
  carousel: AutopilotCarousel;
  name: string;
}
