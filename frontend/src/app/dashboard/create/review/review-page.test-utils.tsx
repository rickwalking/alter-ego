"use client";

import { useState } from "react";
import { vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import type { EditorialWorkflowState } from "@/modules/publishing";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import type { CreateWorkflowApi } from "@/app/dashboard/create/workspace/create-workflow-panel-state";
import { INSURANCE_PROFILE } from "@/test/company-profile";
import { render } from "@/test/utils";
import { ReviewPage } from "./review-page";

/** Renders the review and publish page against a server that answers from a list. */

interface Answer {
  status?: number;
  body?: unknown;
}
type Answers = Record<string, Answer | (() => Answer)>;

export interface Sent {
  /** Method and path. */
  route: string;
  body: unknown;
}

const NO_CONTENT = 204;
const NOT_FOUND = 404;
const NO_BODY_STATUSES: ReadonlySet<number> = new Set([NO_CONTENT]);

const TEAM = [
  {
    role: "review",
    name: "Clareza",
    default_name: "Clareza",
    way_of_working: "",
    takes_instructions: true,
  },
];

export const STATUS_ROUTE = "GET /api/carousels/p1/publish/instagram/status";
export const LINKEDIN_ROUTE = "GET /api/carousels/p1/publish/linkedin";
export const PUBLISH_ROUTE = "POST /api/carousels/p1/publish/instagram";

const BASE_ANSWERS: Answers = {
  "GET /api/studio-team": { body: TEAM },
  [STATUS_ROUTE]: { body: { state: "none" } },
  [LINKEDIN_ROUTE]: {
    body: {
      offered: false,
      connection: null,
      post: { state: "none", scheduled_at: null, address: null, problem: null },
    },
  },
  "GET /api/carousels/p1/copy/versions": {
    body: { project_id: "p1", versions: [], next_before: null },
  },
  "GET /api/public/blog-posts": {
    body: { items: [], total: 0, limit: 1, offset: 0 },
  },
};

/** Stands in for the server; anything it does not know is a 404. */
export function serve(extra: Answers = {}): Sent[] {
  const answers: Answers = { ...BASE_ANSWERS, ...extra };
  const sent: Sent[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL, init?: RequestInit) => {
      const url = new URL(String(input), "http://localhost");
      const route = `${init?.method ?? "GET"} ${url.pathname}`;
      const body: unknown =
        typeof init?.body === "string" ? JSON.parse(init.body) : undefined;
      sent.push({ route, body });
      const found = answers[route] ?? { status: NOT_FOUND, body: {} };
      const answer = typeof found === "function" ? found() : found;
      const status = answer.status ?? 200;
      return Promise.resolve(
        NO_BODY_STATUSES.has(status)
          ? new Response(null, { status })
          : Response.json(answer.body ?? {}, { status }),
      );
    }),
  );
  return sent;
}

function slide(index: number): Record<string, unknown> {
  return {
    slide_index: index,
    slide_type: "content",
    presentation_pt: { heading: `Título ${index}`, body: "Corpo" },
    presentation_en: { heading: `Title ${index}`, body: "Body" },
  };
}

/** A carousel of three slides that waits at the final review. */
export function reviewState(
  overrides: Partial<EditorialWorkflowState> = {},
): EditorialWorkflowState {
  return {
    project_id: "p1",
    current_phase: "final_review",
    phase_status: "awaiting_human",
    research_findings: [],
    outline: [],
    slide_drafts: [],
    status: "draft",
    localized_slides: [slide(1), slide(2), slide(3)],
    lock_version: 4,
    ...overrides,
  } as EditorialWorkflowState;
}

export function approvedState(
  overrides: Partial<EditorialWorkflowState> = {},
): EditorialWorkflowState {
  return reviewState({
    current_phase: "published",
    phase_status: "approved",
    workflow_status: "approved_for_publish",
    ...overrides,
  });
}

/** Scores with one criterion below its minimum. */
export const LOW_SCORES: Record<string, unknown> = {
  rubric_name: "Qualidade",
  overall_score: 64,
  passed: false,
  feedback: "",
  criteria: [
    {
      id: "voice",
      name: "Voz",
      score: 58,
      threshold: 70,
      passed: false,
      feedback: "Frases longas.",
      slides: [2],
    },
    {
      id: "clarity",
      name: "Clareza",
      score: 82,
      threshold: 70,
      passed: true,
      feedback: "",
    },
  ],
};

export function reviewProject(
  overrides: Partial<CarouselProjectResponse> = {},
): CarouselProjectResponse {
  return {
    id: "p1",
    topic: "Agentes",
    title: "Agentes de IA",
    title_en: "AI agents",
    caption: "Uma legenda #ia",
    linkedin_post_pt: "Texto em português",
    linkedin_post_en: "Text in English",
    content_mode: "news_analysis",
    is_public: false,
    updated_at: "2026-12-27T00:00:00Z",
    ...overrides,
  } as CarouselProjectResponse;
}

export interface PageSetup {
  state?: EditorialWorkflowState | null;
  project?: Partial<CarouselProjectResponse>;
  workflow?: Partial<CreateWorkflowApi>;
  /** A company's studio, and whether it may publish. */
  company?: { publishes: boolean };
  answers?: Answers;
  /** What the server says about the carousel once it is read again. */
  reread?: Partial<CarouselProjectResponse>;
}

export interface ShownPage {
  sent: Sent[];
  approve: ReturnType<typeof vi.fn>;
  revise: ReturnType<typeof vi.fn>;
}

/** The carousel is read again when the page asks for it. */
function LivePage({
  setup,
  workflow,
}: Readonly<{
  setup: PageSetup;
  workflow: CreateWorkflowApi;
}>): React.JSX.Element {
  const [project, setProject] = useState(() => reviewProject(setup.project));
  return (
    <ReviewPage
      project={project}
      workflow={workflow}
      refetchProject={() => {
        setProject((old) => ({ ...old, ...setup.reread }));
        return Promise.resolve();
      }}
      failedCard={<p>failed card</p>}
    />
  );
}

export function showPage(setup: PageSetup = {}): ShownPage {
  const { company, state = reviewState() } = setup;
  const sent = serve({
    "GET /api/business-profile": {
      body: {
        ...INSURANCE_PROFILE,
        publication_enabled: company?.publishes === true,
      },
    },
    ...setup.answers,
  });
  const approve = vi.fn(() => Promise.resolve(state));
  const revise = vi.fn(() => Promise.resolve(state));
  const workflow = {
    state,
    loading: false,
    error: null,
    awaitingHumanReview: state?.phase_status === "awaiting_human",
    refreshState: vi.fn(() => Promise.resolve(state)),
    approve,
    revise,
    ...setup.workflow,
  } as unknown as CreateWorkflowApi;
  render(
    <DeploymentProvider personal={company === undefined}>
      <LivePage setup={setup} workflow={workflow} />
    </DeploymentProvider>,
  );
  return { sent, approve, revise };
}

export function routes(sent: readonly Sent[], method = "POST"): string[] {
  return sent
    .map((each) => each.route)
    .filter((route) => route.startsWith(method));
}
