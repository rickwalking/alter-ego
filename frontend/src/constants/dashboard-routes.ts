/** Dashboard App Router paths (neon shell). */
export const DASHBOARD_ROUTES = {
  HOME: "/dashboard",
  /** Introduces the agents to a beginner. */
  MEET_THE_TEAM: "/dashboard/meet-the-team",
  CHAT: "/dashboard/chat",
  CREATE: "/dashboard/create",
  CREATE_WORKSPACE: (id: string) => `/dashboard/create/${id}`,
  /** The last step: review, approve and publish. */
  CREATE_REVIEW: (id: string) => `/dashboard/create/${id}?step=review`,
  CREATE_EDITOR: (id: string) => `/dashboard/create/${id}/editor`,
  BLOG_POSTS: "/dashboard/blog-posts",
  BLOG_POST_EDIT: (id: string) => `/dashboard/blog-posts/${id}/edit`,
  WORKFLOW: "/dashboard/workflow",
  QUEUE: "/dashboard/queue",
  CALENDAR: "/dashboard/calendar",
  RUBRICS: "/dashboard/rubrics",
  PERSONAS: "/dashboard/personas",
  PALETTES: "/dashboard/palettes",
  KNOWLEDGE: "/dashboard/knowledge",
  ANALYTICS: "/dashboard/analytics",
  /** What a company was set up with; only its own studio has the page. */
  STUDIO: "/dashboard/studio",
  /** The same, asking once more whether the studio sells insurance. */
  STUDIO_INSURANCE: "/dashboard/studio?insurance=again",
  /** The Instagram account of the company at work. */
  INSTAGRAM: "/dashboard/instagram",
  ACCOUNT_PASSWORD: "/dashboard/account/password",
} as const;
