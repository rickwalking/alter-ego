import { z } from "zod";

export const sidebarItemSchema = z.object({
  href: z.string(),
  labelKey: z.string(),
  icon: z.string(),
  badge: z.string().optional(),
  access: z.enum(["admin"]).optional(),
  /** Only a company created in the studio has the page. */
  onlyCreated: z.boolean().optional(),
  /** Only a company has the page, listed or created in the studio. */
  onlyCompany: z.boolean().optional(),
});

export const sidebarSectionSchema = z.object({
  sectionKey: z.string(),
  items: z.array(sidebarItemSchema).min(1),
});

export type SidebarSection = z.infer<typeof sidebarSectionSchema>;
