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

/** The carousel whose autopilot is shown, and the step the page shows. */
export interface AutopilotCarousel {
  id: string;
  phase?: string;
  phaseStatus?: string;
  /** Called when the carousel is at another step than the page shows. */
  onBehind: () => Promise<unknown>;
}

export interface StudioTeamCardProps {
  carousel?: AutopilotCarousel;
}

export interface CarouselAutopilotSwitchProps {
  carousel: AutopilotCarousel;
  name: string;
}

export interface AgentFaceProps {
  role: StudioRole;
  name: string;
  /** Large beside what the person says, small in a line of text, a portrait to introduce them. */
  size?: "small" | "medium" | "large" | "portrait";
  /** A soft ring around the portrait while the person works. */
  working?: boolean;
}
