/**
 * `studio-team`: who does each step of a carousel, and how they should work.
 *
 * This barrel is the only import surface for other modules and `app/`.
 */

export { AgentFace } from "./components/agent-face";
export { AutopilotDefaultSwitch } from "./components/autopilot-default-switch";
export { StudioTeamCard } from "./components/studio-team-card";
export { ROLE_OF_PHASE } from "./constants";
export { useAgentName, useStudioTeam } from "./hooks/use-studio-team";
export type { StudioRole } from "@/schemas/studio-team";
