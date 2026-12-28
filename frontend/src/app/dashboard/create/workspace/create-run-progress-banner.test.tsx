/** Gherkin: tests/features/agent-status-ae0739.feature */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import {
  EDITORIAL_RUN_REFRESH_MS,
  EDITORIAL_RUN_USUAL_MAX_MS,
  EDITORIAL_RUN_USUAL_MS,
} from "@/constants/editorial-workflow";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { STUDIO_ROLE_VALUES } from "@/schemas/studio-team";
import { CreateRunProgressBanner } from "./create-run-progress-banner";

vi.unmock("next-intl");

const api = vi.hoisted(() => ({ call: vi.fn<() => Promise<unknown>>() }));
vi.mock("@/lib/api-client", () => ({ apiCall: api.call }));

const MESSAGES = { en, pt } as const;
type Locale = keyof typeof MESSAGES;

const NAMES = ["Zaya", "Tomás", "Lia", "Davi", "Lauren", "Lohan"];

function serveTeam(writer = "Lia"): void {
  api.call.mockResolvedValue(
    STUDIO_ROLE_VALUES.map((role, at) => ({
      role,
      name: role === "writing" ? writer : (NAMES[at] ?? ""),
      default_name: NAMES[at] ?? "",
      way_of_working: "",
      takes_instructions: true,
    })),
  );
}

function running(
  overrides: Partial<EditorialWorkflowState> = {},
): EditorialWorkflowState {
  return {
    project_id: "p1",
    current_phase: "outline",
    phase_status: "in_progress",
    research_findings: [{ title: "a source" }],
    outline: [],
    slide_drafts: [],
    status: "draft",
    ...overrides,
  };
}

interface Shown {
  locale?: Locale;
  runningAction?: string;
  onCheckAgain?: () => unknown;
}

function show(
  state: EditorialWorkflowState,
  { locale = "pt", runningAction, onCheckAgain = () => undefined }: Shown = {},
): ReturnType<typeof render> {
  return render(
    <NextIntlClientProvider locale={locale} messages={MESSAGES[locale]}>
      <QueryClientProvider client={new QueryClient()}>
        <DeploymentProvider personal={false} company="mercado-aurora">
          <CreateRunProgressBanner
            state={state}
            runningAction={runningAction}
            onCheckAgain={onCheckAgain}
          />
        </DeploymentProvider>
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
}

const portrait = (container: HTMLElement): string =>
  new URL(container.querySelector("img")?.src ?? "about:blank").pathname;

const roleOf = (name: string): string =>
  STUDIO_ROLE_VALUES[NAMES.indexOf(name)] ?? "";

function startedAgo(ms: number): string {
  return new Date(Date.now() - ms).toISOString();
}

beforeEach(() => serveTeam());
afterEach(() => vi.useRealTimers());

describe("what the person says", () => {
  // Scenario: The person of the work speaks
  it.each([
    [
      { act: "reading", site: "exame.com" },
      "Zaya",
      "Estou lendo exame.com. Só guardo o que tem fonte.",
    ],
    [
      { act: "reading" },
      "Zaya",
      "Estou lendo uma página. Só guardo o que tem fonte.",
    ],
    [{ act: "searching" }, "Zaya", "Estou procurando fontes sobre o seu tema."],
    [
      { act: "searching", done: 5, dropped: 3 },
      "Zaya",
      "Achei 5 fontes boas e descartei 3.",
    ],
    [{ act: "searching", done: 5, dropped: 0 }, "Zaya", "Achei 5 fontes boas."],
    [
      { act: "summing_up", done: 1, total: 4, site: "exame.com" },
      "Zaya",
      "Estou resumindo o que diz exame.com.",
    ],
    [
      { act: "summing_up", done: 1, total: 4 },
      "Zaya",
      "Estou resumindo uma das fontes.",
    ],
    [
      { act: "planning" },
      "Tomás",
      "Estou decidindo o que vem primeiro: o gancho muda tudo.",
    ],
    [
      { act: "writing", done: 2, total: 7 },
      "Lia",
      "Estou escrevendo os slides.",
    ],
    [
      { act: "voice", done: 2, total: 7 },
      "Lia",
      "Estou relendo os slides para ver se têm a sua voz.",
    ],
    [{ act: "translating" }, "Lia", "Estou passando os slides para o inglês."],
    [{ act: "posts" }, "Lia", "Estou escrevendo a legenda e os posts."],
    [
      { act: "checking" },
      "Lauren",
      "Estou lendo tudo como se nunca tivesse visto o tema.",
    ],
  ])("for %j", async (work, name, words) => {
    const { container } = show(running({ run_work: work }));
    expect(await screen.findByText(name)).toBeInTheDocument();
    expect(screen.getByText(words)).toBeInTheDocument();
    expect(portrait(container)).toBe(`/studio-team/${roleOf(name)}.webp`);
    expect(screen.getByTestId("working-ring")).toHaveClass(
      "motion-safe:animate-pulse",
    );
  });

  // Scenario: The person of the work speaks
  it.each([
    [{ act: "summing_up", done: 1, total: 4 }, "1 de 4 fontes lidas"],
    [{ act: "writing", done: 2, total: 7 }, "2 de 7 slides escritos"],
    [{ act: "voice", done: 0, total: 7 }, "0 de 7 slides relidos"],
  ])("counts what is known for %j", (work, fact) => {
    show(running({ run_work: work }));
    expect(screen.getByTestId("run-facts")).toHaveTextContent(fact);
  });

  it("shows no count that was not told", () => {
    show(running({ run_work: { act: "writing" } }));
    expect(screen.queryByTestId("run-facts")).toBeNull();
  });

  // Scenario: Few sources are called few
  it.each([
    [0, "Ainda não achei uma fonte que preste."],
    [1, "Só achei 1 fonte que presta."],
    [2, "Só achei 2 fontes que prestam."],
  ])("says that %i sources are few", (done, words) => {
    show(running({ run_work: { act: "searching", done, dropped: 4 } }));
    expect(screen.getByText(words)).toBeInTheDocument();
  });

  // Scenario: The slides are named
  it("names a slide that is too close to another", () => {
    show(running({ run_work: { act: "telling_apart", slides: [4] } }));
    expect(
      screen.getByText(
        "O slide 4 está parecido com outro. Estou reescrevendo.",
      ),
    ).toBeInTheDocument();
  });

  it.each([
    [[], "Um trecho ainda não está bom. Estou reescrevendo."],
    [[4], "O slide 4 ainda não está bom. Estou reescrevendo."],
    [[2, 5], "Os slides 2 e 5 ainda não estão bons. Estou reescrevendo."],
  ])("names the slides %j", (slides, words) => {
    show(running({ run_work: { act: "rewriting", slides } }));
    expect(screen.getByText(words)).toBeInTheDocument();
  });

  it("speaks English on an English page", () => {
    show(running({ run_work: { act: "rewriting", slides: [2, 5] } }), {
      locale: "en",
    });
    expect(
      screen.getByText(
        "Slides 2 and 5 are not good enough yet. I am rewriting them.",
      ),
    ).toBeInTheDocument();
  });

  // Scenario: A renamed person keeps the new name
  it("shows the name the company gave", async () => {
    serveTeam("Bento");
    const { container } = show(running({ run_work: { act: "writing" } }));
    expect(await screen.findByText("Bento")).toBeInTheDocument();
    expect(portrait(container)).toBe("/studio-team/writing.webp");
  });

  it("shows the role until the team is known", () => {
    api.call.mockReturnValue(new Promise(() => undefined));
    show(running({ run_work: { act: "writing" } }));
    expect(screen.getByText("Texto")).toBeInTheDocument();
  });
});

describe("the pictures", () => {
  function drawing(...statuses: string[]): EditorialWorkflowState {
    return running({
      current_phase: "design",
      phase_progress: {
        phase: "generating_images",
        label: "pictures",
        slides: statuses.map((status, at) => ({ number: at + 1, status })),
      },
    });
  }

  // Scenario: The designer counts the pictures
  it("names the slides being drawn and counts the ready ones", async () => {
    show(drawing("done", "in_flight", "in_flight", "pending"));
    expect(await screen.findByText("Davi")).toBeInTheDocument();
    expect(
      screen.getByText("Estou desenhando os slides 2 e 3."),
    ).toBeInTheDocument();
    expect(screen.getByTestId("run-facts")).toHaveTextContent(
      "1 de 4 imagens prontas",
    );
  });

  // Scenario: A picture that failed is told
  it("tells a failure while the others go on", () => {
    show(drawing("failed", "in_flight"));
    expect(
      screen.getByText("A imagem do slide 1 não saiu. Sigo com as outras."),
    ).toBeInTheDocument();
  });

  // Scenario: Ready pictures are not drawn again
  it("leaves the last step to the reviewer", async () => {
    show({
      ...drawing("in_flight", "in_flight"),
      current_phase: "final_review",
      run_phase: "final_review",
    });
    expect(await screen.findByText("Lauren")).toBeInTheDocument();
    expect(screen.queryByText(/desenhando/)).not.toBeInTheDocument();
  });

  it("draws nothing once every picture ended", () => {
    show({ ...drawing("done", "failed"), run_phase: "images" });
    expect(screen.getByText("Estou cuidando das imagens.")).toBeInTheDocument();
  });
});

describe("when the run told nothing", () => {
  // Scenario: Nothing was told yet
  it.each([
    ["research", "Zaya", "Estou cuidando da pesquisa."],
    ["outline", "Tomás", "Estou cuidando da ordem dos slides."],
    ["content", "Lia", "Estou cuidando dos textos."],
    ["design", "Davi", "Estou cuidando do visual dos slides."],
    ["images", "Davi", "Estou cuidando das imagens."],
    ["final_review", "Lauren", "Estou cuidando da revisão final."],
  ])("says who has the step %s", async (phase, name, words) => {
    show(running({ run_phase: phase }));
    expect(await screen.findByText(name)).toBeInTheDocument();
    expect(screen.getByText(words)).toBeInTheDocument();
  });

  it.each([
    ["approve", "Estou cuidando dos textos."],
    ["revise", "Estou cuidando da ordem dos slides."],
  ])("knows the step from the decision %s of this page", (action, words) => {
    show(running(), { runningAction: action });
    expect(screen.getByText(words)).toBeInTheDocument();
  });

  it("knows the first step by its empty research", () => {
    show(running({ current_phase: "research", research_findings: [] }));
    expect(screen.getByText("Estou cuidando da pesquisa.")).toBeInTheDocument();
  });

  // Scenario: Nobody knows who has the carousel
  it.each([
    [{}],
    [{ run_phase: "published" }],
    [{ run_work: { act: "brand_new_work" } }],
    [{ current_phase: "research" }],
  ])("names no work for %j", (given) => {
    show(running(given));
    expect(
      screen.getByText(
        "Este carrossel está andando. Já digo quem está com ele.",
      ),
    ).toBeInTheDocument();
  });
});

describe("the wait for a turn", () => {
  // Scenario: The step waits for its turn
  it.each([
    [0, "O seu carrossel é o próximo."],
    [1, "Falta terminar 1 carrossel e eu começo o seu."],
    [3, "Faltam 3 carrosséis e eu começo o seu."],
  ])("with %i ahead", async (ahead, words) => {
    show(
      running({
        waiting_ahead: ahead,
        run_phase: "content",
        run_started_at: startedAgo(EDITORIAL_RUN_USUAL_MAX_MS * 2),
      }),
    );
    const box = screen.getByTestId("run-waiting-banner");
    expect(await within(box).findByText("Lia")).toBeInTheDocument();
    expect(within(box).getByText(words)).toBeInTheDocument();
    expect(within(box).getByTestId("run-facts").textContent).toBe(
      "Pode fechar a página, eu começo do mesmo jeito.",
    );
    expect(screen.queryByTestId("working-ring")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });
});

describe("the time", () => {
  it("tells how long ago it started, without seconds", () => {
    show(running({ run_started_at: startedAgo(125_000) }));
    expect(screen.getByTestId("run-facts").textContent).toBe(
      "começou há 2 min",
    );
  });

  // Scenario: The designer draws while a person edits
  it("counts in tens of seconds during the first minute", () => {
    show(running({ run_started_at: startedAgo(25_000) }));
    expect(screen.getByTestId("run-facts").textContent).toBe("começou há 20 s");
  });

  it.each([[null], ["not a date"], [startedAgo(5_000)]])(
    "is not shown for %j",
    (started) => {
      show(running({ run_started_at: started }));
      expect(screen.queryByTestId("run-facts")).toBeNull();
    },
  );

  // Scenario: The live box is not read aloud every minute
  it("is outside of what a screen reader announces", () => {
    show(running({ run_started_at: startedAgo(125_000) }));
    const announced = screen.getByRole("status");
    expect(announced).not.toContainElement(screen.getByTestId("run-facts"));
    expect(announced).toHaveTextContent("Este carrossel está andando.");
  });

  // Scenario: A step that takes longer than it usually does
  it.each([
    ["outline", EDITORIAL_RUN_USUAL_MS.outline ?? 0],
    ["content", EDITORIAL_RUN_USUAL_MS.content ?? 0],
    [null, EDITORIAL_RUN_USUAL_MAX_MS],
  ])("is slow only past what %s takes", (phase, usual) => {
    const check = vi.fn();
    const at = (ms: number) =>
      running({ run_phase: phase, run_started_at: startedAgo(ms) });
    const first = show(at(usual - 5_000));
    expect(screen.queryByText("Está demorando mais que o normal.")).toBeNull();
    first.unmount();

    show(at(usual + 5_000), { onCheckAgain: check });
    expect(
      screen.getByText("Está demorando mais que o normal."),
    ).toBeInTheDocument();
    check.mockClear();
    fireEvent.click(
      screen.getByRole("button", { name: "Verificar novamente" }),
    );
    expect(check).toHaveBeenCalledTimes(1);
  });
});

it("reads the state again while it shows, and stops when it goes away", () => {
  vi.useFakeTimers();
  const refresh = vi.fn();
  const { unmount } = show(running({ waiting_ahead: 1 }), {
    onCheckAgain: refresh,
  });
  expect(refresh).toHaveBeenCalledTimes(1);
  vi.advanceTimersByTime(EDITORIAL_RUN_REFRESH_MS * 2);
  expect(refresh).toHaveBeenCalledTimes(3);
  unmount();
  vi.advanceTimersByTime(EDITORIAL_RUN_REFRESH_MS * 2);
  expect(refresh).toHaveBeenCalledTimes(3);
});

// Scenario: Pressing twice sends one request
it("shows that it is checking, and takes one press at a time", async () => {
  let answer: () => void = () => undefined;
  const check = vi.fn(
    () =>
      new Promise<void>((resolve) => {
        answer = resolve;
      }),
  );
  show(
    running({
      run_phase: null,
      run_started_at: startedAgo(EDITORIAL_RUN_USUAL_MAX_MS + 5_000),
    }),
    { onCheckAgain: check },
  );
  check.mockClear();
  const button = screen.getByRole("button", { name: "Verificar novamente" });
  fireEvent.click(button);
  expect(button).toHaveAttribute("aria-busy", "true");
  fireEvent.click(button);
  expect(check).toHaveBeenCalledTimes(1);
  await act(async () => {
    answer();
    await Promise.resolve();
  });
  expect(button).toBeEnabled();
});
