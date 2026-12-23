import { withAlpha } from "@/constants/neon";
import {
  RUBRIC_COLORS,
  type RubricColorKey,
} from "@/modules/editorial-operations";

export type ScoreLevel = "excellent" | "good" | "poor";

const DIM_ALPHA = 0.122;

export function dimColor(color: string): string {
  return withAlpha(color, DIM_ALPHA);
}

export function getScoreClass(level: ScoreLevel): {
  bg: string;
  color: string;
} {
  const map: Record<ScoreLevel, { bg: string; color: string }> = {
    excellent: { bg: dimColor(RUBRIC_COLORS.teal), color: RUBRIC_COLORS.teal },
    good: { bg: dimColor(RUBRIC_COLORS.cyan), color: RUBRIC_COLORS.cyan },
    poor: { bg: dimColor(RUBRIC_COLORS.red), color: RUBRIC_COLORS.red },
  };
  return map[level];
}

export function getRubricColor(color: RubricColorKey): string {
  return RUBRIC_COLORS[color];
}
