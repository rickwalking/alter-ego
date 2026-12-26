import {
  NEON_AMBER,
  NEON_CYAN,
  NEON_GREEN,
  NEON_MAGENTA,
  NEON_PURPLE,
  NEON_TEAL,
} from "@/constants/neon";
import type { StudioRole } from "@/schemas/studio-team";

/** The limits the API refuses to pass. */
export const NAME_MAX_CHARS = 40;
export const WAY_OF_WORKING_MAX_CHARS = 500;

export const AUTOPILOT_ROLE: StudioRole = "autopilot";

/** How often the state is read while the autopilot may decide a waiting step. */
export const AUTOPILOT_REFRESH_MS = 5_000;

/** The same while it is off: another page or person may turn it on. */
export const AUTOPILOT_IDLE_REFRESH_MS = 30_000;

/** The color of each member's initial. */
export const ROLE_COLORS: Readonly<Record<StudioRole, string>> = {
  research: NEON_CYAN,
  story: NEON_AMBER,
  writing: NEON_MAGENTA,
  design: NEON_PURPLE,
  review: NEON_GREEN,
  autopilot: NEON_TEAL,
};
