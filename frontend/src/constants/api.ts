/** Client-side API base path (the Next.js BFF route prefix). */
export const API_BASE = "/api";

/** API endpoint paths. */
export const API_ENDPOINTS = {
  AUTH_LOGIN: "/api/auth/token",
  AUTH_ME: "/api/auth/me",
  AUTH_RENEW: "/api/auth/renew",
  AUTH_LOGOUT: "/api/auth/logout",
  AUTH_CHANGE_PASSWORD: "/api/auth/change-password",
  ADMIN_USERS: "/api/admin/users",
  ADMIN_USER_BY_ID: (id: string) => `/api/admin/users/${id}`,
  ADMIN_USER_RESET_PASSWORD: (id: string) =>
    `/api/admin/users/${id}/reset-password`,
  DOCUMENTS: "/api/documents",
  DOCUMENT_BY_ID: (id: string) => `/api/documents/${id}`,
  DOCUMENT_REPROCESS: (id: string) => `/api/documents/${id}/reprocess`,
  DOCUMENT_SCOPE: (id: string) => `/api/documents/${id}/scope`,
  DOCUMENT_UPLOAD: "/api/documents/upload",
  KNOWLEDGE_CAROUSEL_SOURCES: "/api/knowledge/carousel-sources",
  CONVERSATIONS: "/api/conversations/",
  CONVERSATIONS_ALTER_EGO: "/api/conversations/?origin=alter_ego",
  CONVERSATION_BY_ID: (id: string) => `/api/conversations/${id}`,
  CONVERSATION_MESSAGES: (id: string) => `/api/conversations/${id}/messages`,
  CONVERSATION_CHAT: (id: string) => `/api/conversations/${id}/chat`,
  CONVERSATION_CHAT_STREAM: (id: string) =>
    `/api/conversations/${id}/chat/stream`,
  CONVERSATION_PUBLISH_CHAT_STREAM: (id: string) =>
    `/api/conversations/${id}/publish-chat/stream`,
  SEARCH: "/api/search",
  PALETTES: "/api/palettes",
  PALETTE_GENERATE: "/api/palettes/generate",
  PALETTE_BY_ID: (id: string) => `/api/palettes/${id}`,
  CAROUSELS: "/api/carousels",
  COVER_PROMPT_IDEAS: "/api/carousels/cover-prompt-ideas",
  CAROUSEL_BY_ID: (id: string) => `/api/carousels/${id}`,
  CAROUSEL_BLOG: (id: string) => `/api/carousels/${id}/blog`,
  CAROUSEL_PREVIEW_BLOG: (id: string, lang: string) =>
    `/api/carousels/${id}/preview/blog/${lang}`,
  CAROUSEL_PREVIEW_DESIGN: (id: string, lang: string) =>
    `/api/carousels/${id}/preview/design/${lang}`,
  CAROUSEL_PREVIEW_IMAGE: (id: string, filename: string) =>
    `/api/carousels/${id}/preview/images/${filename}`,
  CAROUSEL_BLOG_LANG: (id: string, lang: string) =>
    `/api/carousels/${id}/blog/${lang}`,
  CAROUSEL_DESIGN: (id: string, lang?: string) => {
    const query = lang ? `?lang=${lang}` : "";
    return `/api/carousels/${id}/design${query}`;
  },
  CAROUSEL_SLIDES: (id: string) => `/api/carousels/${id}/slides`,
  SLIDE_EDITOR: (id: string) => `/api/carousels/${id}/editor`,
  SLIDE_EDITOR_DRAWING: (id: string, lang: string) =>
    `/api/carousels/${id}/editor/drawing/${lang}`,
  SLIDE_EDITOR_READABILITY: (
    id: string,
    { slide, language }: { slide: number | string; language: string },
  ) => `/api/carousels/${id}/editor/slides/${slide}/readability/${language}`,
  SLIDE_EDITOR_VERSIONS: (id: string) => `/api/carousels/${id}/editor/versions`,
  SLIDE_EDITOR_VERSION: (id: string, version: number) =>
    `/api/carousels/${id}/editor/versions/${version}`,
  SLIDE_EDITOR_REWORD: (id: string) => `/api/carousels/${id}/editor/reword`,
  SLIDE_EDITOR_PICTURES: (id: string) => `/api/carousels/${id}/editor/pictures`,
  SLIDE_EDITOR_PICTURE_CHOICES: (
    id: string,
    { source, offset }: { source: string; offset: number },
  ) =>
    `/api/carousels/${id}/editor/picture-choices?source=${source}&offset=${String(offset)}`,
  SLIDE_EDITOR_PICTURE_KEEP: (id: string) =>
    `/api/carousels/${id}/editor/picture-choices`,
  SLIDE_EDITOR_PICTURE_UPLOAD: (id: string) =>
    `/api/carousels/${id}/editor/picture-choices/upload`,
  SLIDE_EDITOR_PHOTOS: (id: string) => `/api/carousels/${id}/editor/photos`,
  SLIDE_EDITOR_PHOTO_SEARCH: (id: string, wanted: Record<string, string>) =>
    `/api/carousels/${id}/editor/photos?${new URLSearchParams(wanted).toString()}`,
  SLIDE_EDITOR_PICTURE_REQUESTS: (id: string) =>
    `/api/carousels/${id}/editor/picture-requests`,
  SLIDE_EDITOR_FINISH: (id: string) => `/api/carousels/${id}/editor/finish`,
  CAROUSEL_COPY: (id: string) => `/api/carousels/${id}/copy`,
  CAROUSEL_COPY_VERSIONS: (id: string) => `/api/carousels/${id}/copy/versions`,
  CAROUSEL_GENERATION_LOG: (id: string) =>
    `/api/carousels/${id}/generation-log`,
  CAROUSEL_COPY_VERSION_RESTORE: (id: string, versionNumber: number) =>
    `/api/carousels/${id}/copy/versions/${versionNumber}/restore`,
  CAROUSEL_PUBLIC: (id: string) => `/api/carousels/${id}/public`,
  CAROUSEL_IMAGE: (id: string, filename: string) =>
    `/api/carousels/${id}/images/${filename}`,
  CAROUSEL_PDF: (id: string) => `/api/carousels/${id}/pdf`,
  CAROUSEL_PUBLISH_INSTAGRAM: (id: string) =>
    `/api/carousels/${id}/publish/instagram`,
  CAROUSEL_PUBLISH_INSTAGRAM_STATUS: (id: string) =>
    `/api/carousels/${id}/publish/instagram/status`,
  /** PUT a time to schedule the Instagram publish, DELETE to cancel it. */
  CAROUSEL_PUBLISH_INSTAGRAM_SCHEDULE: (id: string) =>
    `/api/carousels/${id}/publish/instagram/schedule`,
  /** The schedule picker's recommended days and times. */
  CAROUSEL_PUBLISH_INSTAGRAM_SLOTS: (id: string) =>
    `/api/carousels/${id}/publish/instagram/slots`,
  CAROUSEL_PUBLISH: (id: string) => `/api/carousels/${id}/publish`,
  CAROUSEL_UNPUBLISH: (id: string) => `/api/carousels/${id}/unpublish`,
  CAROUSEL_REPAIR: (id: string) => `/api/carousels/${id}/repair`,
  CAROUSEL_REPUBLISH: (id: string) => `/api/carousels/${id}/republish`,
  /** The POV slide-1 cover picker on the publish step. */
  CAROUSEL_COVER_OPTIONS: (id: string) => `/api/carousels/${id}/cover-options`,
  CAROUSEL_COVER: (id: string) => `/api/carousels/${id}/cover`,
  /** The covers generated for earlier carousels, to use again. */
  SAVED_COVERS: "/api/carousels/saved-covers",
  SAVED_COVER: (id: string) => `/api/carousels/saved-covers/${id}`,
  SAVED_COVER_IMAGE: (id: string) => `/api/carousels/saved-covers/${id}/image`,
  /** Grok covers generated from the owner's library photos. */
  CAROUSEL_COVER_GENERATIONS: (id: string) =>
    `/api/carousels/${id}/cover-generations`,
  CAROUSEL_STRATEGIES: "/api/carousels/strategies",
  CAROUSEL_STRATEGY_APPLY: (id: string) => `/api/carousels/${id}/strategy`,
  /** The owner's slide-1 hook pick at the outline gate. */
  CAROUSEL_HOOK: (id: string) => `/api/carousels/${id}/hook`,
  /** The owner's photo library and the POV slide-1 photo. */
  CREATOR_ASSETS: "/api/carousels/creator-assets",
  CREATOR_ASSET_IMAGE: (id: string) =>
    `/api/carousels/creator-assets/${id}/image`,
  CREATOR_ASSET_BY_ID: (id: string) => `/api/carousels/creator-assets/${id}`,
  CAROUSEL_WORKFLOW_START: (id: string) =>
    `/api/carousels/${id}/workflow/start`,
  CAROUSEL_WORKFLOW_STATE: (id: string) =>
    `/api/carousels/${id}/workflow/state`,
  CAROUSEL_WORKFLOW_RESUME: (id: string) =>
    `/api/carousels/${id}/workflow/resume`,
  CAROUSEL_RETRY: (id: string) => `/api/carousels/${id}/workflow/retry`,
  CAROUSEL_WORKFLOW_STREAM: (id: string) =>
    `/api/carousels/${id}/workflow/stream`,
  BLOG_POSTS: "/api/blog-posts",
  BLOG_POST_BY_ID: (id: string) => `/api/blog-posts/${id}`,
  /** Generation entry point: 202 plus a draft; the editor then polls. */
  BLOG_POST_FROM_CAROUSEL: "/api/blog-posts/from-carousel",
  BLOG_POST_GENERATE: "/api/blog-posts/generate",
  BLOG_POST_GENERATION_RETRY: (id: string) =>
    `/api/blog-posts/${id}/generation/retry`,
  PUBLIC_BLOG_POSTS: "/api/public/blog-posts",
  PUBLIC_BLOG_POST_FOR_CAROUSEL: (projectId: string) =>
    `/api/public/blog-posts?project_id=${projectId}&limit=1`,
  PUBLIC_BLOG_POST_BY_ID: (id: string) => `/api/public/blog-posts/${id}`,
  BLOG_POST_VERSIONS: (id: string) => `/api/blog-posts/${id}/versions`,
  BLOG_POST_AI_SUGGEST: (id: string) => `/api/blog-posts/${id}/ai-suggest`,
  BLOG_POST_AI_IMPROVE: (id: string) => `/api/blog-posts/${id}/ai-improve`,
  BUSINESS_PROFILE: "/api/business-profile",
  BUSINESS_PROFILE_CHOICES: "/api/business-profile/choices",
  BUSINESS_PROFILE_ANSWERS: "/api/business-profile/answers",
  COMPANY_DOCUMENTS: "/api/business-profile/documents",
  COMPANY_DOCUMENT: (id: string) => `/api/business-profile/documents/${id}`,
  COMPANY_INSTAGRAM: "/api/business-profile/instagram",
  COMPANY_INSTAGRAM_CHECK: "/api/business-profile/instagram/check",
  COMPANY_INSTAGRAM_AUTOMATIC: "/api/business-profile/instagram/automatic",
  CAROUSEL_COMPANY_INSTAGRAM: (id: string) =>
    `/api/carousels/${id}/company-instagram`,
  CAROUSEL_INSURER_APPROVAL: (id: string) =>
    `/api/carousels/${id}/company-instagram/insurer-approval`,
  CAROUSEL_INSURER_PROOF: (id: string, approval: string) =>
    `/api/carousels/${id}/company-instagram/insurer-approval/${approval}/proof`,
  COMPANIES: "/api/admin/companies",
  COMPANY_LIMITS: (key: string) => `/api/admin/companies/${key}/limits`,
  COMPANY_INVITATION: (key: string) => `/api/admin/companies/${key}/invitation`,
  INVITATION_READ: "/api/invitations/read",
  INVITATION_ACCEPT: "/api/invitations/accept",
  STUDIO_TEAM: "/api/studio-team",
  STUDIO_AUTOPILOT_DEFAULT: "/api/studio-team/autopilot/default",
  CAROUSEL_AUTOPILOT: (id: string) => `/api/carousels/${id}/autopilot`,
  STUDIO_TEAM_ROLE: (role: string) => `/api/studio-team/${role}`,
  PERSONAS: "/api/personas",
  PERSONA_VOICE_SCORE: (id: string) => `/api/personas/${id}/voice-score`,
  RUBRICS: "/api/rubrics",
  RUBRIC_EVALUATE: (id: string) => `/api/rubrics/${id}/evaluate`,
  PROJECT_SOURCES: (projectId: string) => `/api/projects/${projectId}/sources`,
  PROJECT_SOURCE_EXTRACT: (projectId: string, sourceId: string) =>
    `/api/projects/${projectId}/sources/${sourceId}/extract`,
  WORKFLOW_BOARD: "/api/workflow-board",
  NOTIFICATIONS: "/api/notifications",
  CONTENT_CALENDAR: "/api/content-calendar",
  BLOG_SCHEDULE: (id: string) => `/api/blog-posts/${id}/schedule`,
  /** Section editor routes (ADR-0025). */
  BLOG_POST_COVER_IMAGE: (id: string) => `/api/blog-posts/${id}/cover/image`,
  BLOG_POST_SECTION_IMAGE: (id: string, sectionId: string) =>
    `/api/blog-posts/${id}/sections/${sectionId}/image`,
  BLOG_POST_SECTION_REWRITE: (id: string, sectionId: string) =>
    `/api/blog-posts/${id}/sections/${sectionId}/rewrite`,
  BLOG_POST_TRANSLATION_EN: (id: string) =>
    `/api/blog-posts/${id}/translations/en`,
  BLOG_POST_RESTORE_VERSION: (id: string, versionNumber: number) =>
    `/api/blog-posts/${id}/restore-version/${versionNumber}`,
  BLOG_POST_SUBMIT_REVIEW: (id: string) =>
    `/api/blog-posts/${id}/submit-review`,
  BLOG_POST_APPROVE: (id: string) => `/api/blog-posts/${id}/approve`,
  BLOG_POST_REJECT: (id: string) => `/api/blog-posts/${id}/reject`,
  BLOG_POST_PUBLISH: (id: string) => `/api/blog-posts/${id}/publish`,
  BLOG_POST_UNPUBLISH: (id: string) => `/api/blog-posts/${id}/unpublish`,
  BLOG_POST_SEO_ANALYZE: (id: string) => `/api/blog-posts/${id}/seo-analyze`,
  BLOG_POST_ACCESSIBILITY_CHECK: (id: string) =>
    `/api/blog-posts/${id}/accessibility-check`,
  BLOG_POST_PLAGIARISM_CHECK: (id: string) =>
    `/api/blog-posts/${id}/plagiarism-check`,
  BLOG_POST_AI_DISCLOSURE: (id: string) =>
    `/api/blog-posts/${id}/ai-disclosure`,
  EDITORIAL_ANALYTICS: "/api/editorial-analytics",
  INSTAGRAM_INSIGHTS: "/api/instagram/insights",
} as const;

/** Route paths for navigation. */
export const ROUTE_PATHS = {
  HOME: "/",
  LOGIN: "/login",
  CHAT: "/dashboard/chat",
  PUBLIC_CHAT: "/chat",
  KNOWLEDGE: "/dashboard/knowledge",
  BLOG: "/blog",
  BLOG_POST: (slug: string) => `/blog/${slug}`,
  CREATE: "/dashboard/create",
  CREATE_WORKSPACE: (id: string) => `/dashboard/create/${id}`,
  ADMIN: "/admin",
  ADMIN_USERS: "/admin/users",
  BLOG_POSTS: "/dashboard/blog-posts",
  BLOG_POST_EDIT: (id: string) => `/dashboard/blog-posts/${id}/edit`,
} as const;

/** HTTP methods. */
export const HTTP_METHODS = {
  GET: "GET",
  POST: "POST",
  PUT: "PUT",
  PATCH: "PATCH",
  DELETE: "DELETE",
} as const;

/** Common HTTP status codes used by API clients. */
export const HTTP_STATUS = {
  OK: 200,
  CREATED: 201,
  ACCEPTED: 202,
  NO_CONTENT: 204,
  /** First redirect status; marks the exclusive upper bound of the 2xx range. */
  MULTIPLE_CHOICES: 300,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  FORBIDDEN: 403,
  NOT_FOUND: 404,
  CONFLICT: 409,
  UNPROCESSABLE_ENTITY: 422,
  PAYLOAD_TOO_LARGE: 413,
  TOO_MANY_REQUESTS: 429,
  INTERNAL_SERVER_ERROR: 500,
  BAD_GATEWAY: 502,
  SERVICE_UNAVAILABLE: 503,
  GATEWAY_TIMEOUT: 504,
} as const;

/** Content types. */
export const CONTENT_TYPES = {
  JSON: "application/json",
  FORM_DATA: "multipart/form-data",
} as const;

/** Available blog languages. */
export const BLOG_LANGUAGES = {
  PORTUGUESE: "pt",
  ENGLISH: "en",
} as const;

/** Default blog language. */
export const DEFAULT_BLOG_LANGUAGE = BLOG_LANGUAGES.PORTUGUESE;

/** Site URL used for SEO metadata and sitemap generation. */
export const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL ?? "https://marinssolutions.com";

/** Default backend URL for server-side API route proxies. */
export const DEFAULT_BACKEND_URL =
  process.env.API_BASE_URL ?? "http://localhost:8000";

/**
 * In-cluster backend URL used when running inside Docker / production and no
 * explicit `API_BASE_URL` override is provided. The hop stays on the private
 * Docker network and TLS terminates at the edge proxy, so it is plain HTTP.
 */
export const PRODUCTION_BACKEND_URL = "http://backend:8000";

/**
 * How long the Next.js rewrites wait for the backend (their default is 30 s).
 * Only setups without nginx use them. The slowest answers take longer than that:
 * "Mais ideias" may take 75 s.
 */
export const BACKEND_PROXY_TIMEOUT_MS = 120_000;

/** Production Node environment name. */
const PRODUCTION_NODE_ENV = "production";

/**
 * Resolve the backend base URL for server-side API route proxies (BFF).
 *
 * Prefers an explicit `API_BASE_URL` override, then falls back to the
 * in-cluster URL in production and the default (localhost) URL in dev.
 * Centralizes the previously duplicated `resolveBackendUrl()` helpers.
 */
export function resolveBackendUrl(): string {
  return (
    process.env.API_BASE_URL ??
    (process.env.NODE_ENV === PRODUCTION_NODE_ENV
      ? PRODUCTION_BACKEND_URL
      : DEFAULT_BACKEND_URL)
  );
}
