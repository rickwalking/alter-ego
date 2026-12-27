import {
  NEON_AMBER,
  NEON_CYAN,
  NEON_GREEN,
  NEON_MAGENTA,
  NEON_PURPLE,
  NEON_TEAL,
} from "@/constants/neon";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { StudioRole } from "@/schemas/studio-team";

/** The limits the API refuses to pass. */
export const NAME_MAX_CHARS = 40;
export const WAY_OF_WORKING_MAX_CHARS = 500;

/** Who makes each step of the workflow. */
export const ROLE_OF_PHASE: Readonly<Record<string, StudioRole>> = {
  [EDITORIAL_PHASES.RESEARCH]: "research",
  [EDITORIAL_PHASES.OUTLINE]: "story",
  [EDITORIAL_PHASES.CONTENT]: "writing",
  [EDITORIAL_PHASES.DESIGN]: "design",
  [EDITORIAL_PHASES.IMAGES]: "design",
  [EDITORIAL_PHASES.FINAL_REVIEW]: "review",
};

export const AUTOPILOT_ROLE: StudioRole = "autopilot";

/** How often the state is read while the autopilot may decide a waiting step. */
export const AUTOPILOT_REFRESH_MS = 5_000;

/** The same while it is off: another page or person may turn it on. */
export const AUTOPILOT_IDLE_REFRESH_MS = 30_000;

/** The color of the ring around each member's portrait, and of the initial without it. */
export const ROLE_COLORS: Readonly<Record<StudioRole, string>> = {
  research: NEON_CYAN,
  story: NEON_AMBER,
  writing: NEON_MAGENTA,
  design: NEON_PURPLE,
  review: NEON_GREEN,
  autopilot: NEON_TEAL,
};

/** The portraits are stored at three times the size they are shown at. */
export const PORTRAIT_SIZE_PX = 144;

/** The portrait belongs to the role: a member who gets another name keeps it. */
export const ROLE_PORTRAITS: Readonly<Record<StudioRole, string>> = {
  research: "/studio-team/research.webp",
  story: "/studio-team/story.webp",
  writing: "/studio-team/writing.webp",
  design: "/studio-team/design.webp",
  review: "/studio-team/review.webp",
  autopilot: "/studio-team/autopilot.webp",
};
