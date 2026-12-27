import { z } from "zod";
import { neonBadgeVariantSchema } from "@/schemas/neon-badge";
import { studioAgentSchema } from "@/schemas/studio-team";

export const kanbanCardSchema = z.object({
  id: z.string(),
  title: z.string(),
  description: z.string(),
  phase: z.string(),
  phaseStatus: z.string(),
  statusKey: z.string(),
  statusVariant: neonBadgeVariantSchema.optional(),
  statusPulse: z.boolean().optional(),
  updatedAt: z.string().nullable().optional(),
  assignee: z.string().optional(),
  archiveRefusal: z
    .enum(["published", "in_progress", "autopilot"])
    .nullable()
    .optional(),
  canArchive: z.boolean().optional(),
  /** The step a run is making right now. */
  stepNow: z.string().nullable().optional(),
  /** Who makes that step, by the name the studio gave them. */
  worker: studioAgentSchema.pick({ role: true, name: true }).optional(),
});

export const kanbanColumnSchema = z.object({
  phase: z.string(),
  status: z.string(),
  count: z.number().int().nonnegative().optional(),
  cards: z.array(kanbanCardSchema),
});

export type KanbanCard = z.infer<typeof kanbanCardSchema>;
export type KanbanColumn = z.infer<typeof kanbanColumnSchema>;
