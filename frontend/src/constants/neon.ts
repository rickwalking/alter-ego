/**
 * Studio colors. Each is a channel variable of `globals.css`, so a deployment's theme can
 * change them; the values there are the Neon Shell ones.
 */
export const NEON_CYAN = "rgb(var(--rgb-accent))";
export const NEON_CYAN_DIM = "rgb(var(--rgb-accent) / 0.12)";
export const NEON_MAGENTA = "rgb(var(--rgb-magenta))";
export const NEON_MAGENTA_DIM = "rgb(var(--rgb-magenta) / 0.12)";
export const NEON_TEAL = "rgb(var(--rgb-teal))";
export const NEON_TEAL_DIM = "rgb(var(--rgb-teal) / 0.12)";
export const NEON_AMBER = "rgb(var(--rgb-amber))";
export const NEON_AMBER_DIM = "rgb(var(--rgb-amber) / 0.12)";
export const NEON_GREEN = "rgb(var(--rgb-green))";
export const NEON_RED = "rgb(var(--rgb-red))";
export const NEON_PURPLE = "rgb(var(--rgb-purple))";

export const BG_DEEP = "rgb(var(--rgb-ground))";
export const BG_SURFACE = "rgb(var(--rgb-surface))";
export const BG_CARD = "rgb(var(--rgb-card))";
export const BG_ELEVATED = "rgb(var(--rgb-elevated))";
export const BG_SIDEBAR = "rgb(var(--rgb-sidebar))";

export const TEXT = "rgb(var(--rgb-fg) / 0.88)";
export const TEXT_MUTED = "rgb(var(--rgb-fg) / var(--alpha-muted))";
export const TEXT_DIM = "rgb(var(--rgb-fg) / var(--alpha-dim))";

export const CYAN_GRADIENT =
  "linear-gradient(135deg, rgb(var(--rgb-accent)) 0%, rgb(var(--rgb-accent-end)) 100%)";

export const NEON_CARD_BORDER = "rgb(var(--rgb-fg) / 0.06)";
export const NEON_CARD_HOVER_BORDER = "rgb(var(--rgb-accent) / 0.2)";
export const NEON_INPUT_BG = "rgb(var(--rgb-ground) / 0.45)";

export const NEON_BORDER_SUBTLE = "rgb(var(--rgb-accent) / 0.06)";
export const NEON_BORDER_LIGHT = "rgb(var(--rgb-accent) / 0.08)";
export const NEON_BORDER_MEDIUM = "rgb(var(--rgb-accent) / 0.1)";
export const NEON_BORDER_STRONG = "rgb(var(--rgb-accent) / 0.15)";
/** Focus border; the persona avatar reuses it directly (no duplicate-value alias). */
export const NEON_BORDER_FOCUS = "rgb(var(--rgb-accent) / 0.2)";
export const NEON_BORDER_DASHED = "rgb(var(--rgb-accent) / 0.15)";
export const NEON_BORDER_DASHED_HOVER = "rgb(var(--rgb-accent) / 0.35)";
export const NEON_BG_OVERLAY = "rgb(var(--rgb-ground) / 0.3)";
export const NEON_BG_OVERLAY_LIGHT = "rgb(var(--rgb-ground) / 0.15)";
export const NEON_BG_HEADER =
  "rgb(var(--rgb-ground) / var(--alpha-header, 0.6))";
export const NEON_BG_INPUT_BAR = "rgb(var(--rgb-ground) / 0.4)";
export const NEON_BG_INPUT_DARK = "rgb(var(--rgb-shade) / 0.2)";
export const NEON_BG_INPUT_DARKER = "rgb(var(--rgb-shade) / 0.25)";
export const NEON_GLOW_CYAN_SOFT = "0 0 8px rgb(var(--rgb-accent) / 0.3)";
export const NEON_HOVER_BG_CYAN = "rgb(var(--rgb-accent) / 0.03)";
export const NEON_GRADIENT_FEATURED =
  "linear-gradient(135deg, rgb(var(--rgb-accent) / 0.1), rgb(var(--rgb-magenta) / 0.06))";
export const NEON_GRADIENT_CARD =
  "linear-gradient(135deg, rgb(var(--rgb-accent) / 0.08), rgb(var(--rgb-magenta) / 0.04))";

export const NEON_CYAN_BADGE_BG = "rgb(var(--rgb-accent) / 0.15)";
export const NEON_MAGENTA_BADGE_BG = "rgb(var(--rgb-magenta) / 0.15)";
export const NEON_TEAL_BADGE_BG = "rgb(var(--rgb-teal) / 0.15)";
export const NEON_AMBER_BADGE_BG = "rgb(var(--rgb-amber) / 0.15)";
export const NEON_GREEN_BADGE_BG = "rgb(var(--rgb-green) / 0.15)";
export const NEON_RED_BADGE_BG = "rgb(var(--rgb-red) / 0.15)";
export const NEON_RED_DIM_BG = "rgb(var(--rgb-red) / 0.1)";
export const NEON_RED_BORDER = "rgb(var(--rgb-red) / 0.3)";
export const NEON_PROGRESS_GLOW = "0 0 12px rgb(var(--rgb-accent) / 0.3)";
export const NEON_SIDEBAR_LOGO_SHADOW =
  "0 0 12px rgb(var(--rgb-accent) / 0.12), inset 0 0 12px rgb(var(--rgb-accent) / 0.12)";

/** A studio color of this file, which has no alpha of its own, made translucent. */
export function withAlpha(color: string, alpha: number): string {
  return color.replace(/\)$/, ` / ${alpha})`);
}
