/** The board's compact queue summary linking to the queue page. */
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";

import { QUEUE_STATUS } from "@/constants/workflow";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { DeploymentProvider } from "@/components/providers";
import {
  QueueSummaryLink,
  QueueSummarySection,
  queueSummaryCounts,
} from "@/app/dashboard/workflow/queue-summary-link";
import {
  makeQueueBoard as board,
  makeQueueItem as item,
  queueWrapper as wrapper,
} from "@/app/dashboard/queue/queue-panel.test-utils";

const useGenerationQueue = vi.hoisted(() => vi.fn());
vi.mock("next-intl", async (importOriginal) => importOriginal());
vi.mock("@/modules/editorial", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/editorial")>()),
  useGenerationQueue,
}));

const labels = en.workflow.queue.summary;

function renderSummary(
  value: Parameters<typeof QueueSummaryLink>[0]["board"],
): ReturnType<typeof render> {
  return render(wrapper({ children: <QueueSummaryLink board={value} /> }));
}

describe("queueSummaryCounts", () => {
  it("splits the active list into running and queued", () => {
    const counts = queueSummaryCounts(
      board({
        active: [
          item({ id: "a", status: QUEUE_STATUS.RUNNING }),
          item({ id: "b", status: QUEUE_STATUS.QUEUED }),
          item({ id: "c", status: QUEUE_STATUS.RETRY_WAIT }),
        ],
        dead: [item({ id: "d" })],
      }),
    );
    expect(counts).toEqual({ running: 1, queued: 2, dead: 1 });
  });
});

describe("QueueSummaryLink", () => {
  /** Scenario: The board keeps only a queue summary */
  it("links to the queue page with the live segments", () => {
    renderSummary(
      board({
        active: [
          item({ id: "a", status: QUEUE_STATUS.RUNNING }),
          item({ id: "b", status: QUEUE_STATUS.QUEUED }),
          item({ id: "c", status: QUEUE_STATUS.QUEUED }),
        ],
        dead: [item({ id: "d" })],
      }),
    );
    const link = screen.getByTestId("queue-summary-link");
    expect(link).toHaveAttribute("href", "/dashboard/queue");
    expect(link).toHaveTextContent("1 generating");
    expect(link).toHaveTextContent("2 queued");
    expect(link).toHaveTextContent("1 stuck");
  });

  /** Scenario: The board keeps only a queue summary */
  it("reads Fila vazia when the queue is empty", () => {
    renderSummary(board());
    const link = screen.getByTestId("queue-summary-link");
    expect(link).toHaveTextContent(labels.empty);
    expect(link).not.toHaveTextContent(`${labels.label}:`);
  });

  /** Scenario: The board keeps only a queue summary */
  it("renders nothing without queue data (non-admin)", () => {
    const { container } = renderSummary(null);
    expect(container).toBeEmptyDOMElement();
  });

  it("has summary strings in both languages", () => {
    for (const key of ["label", "empty", "running", "queued", "dead"]) {
      expect(labels).toHaveProperty(key);
      expect(pt.workflow.queue.summary).toHaveProperty(key);
    }
  });
});

describe("QueueSummarySection", () => {
  function renderSection(company: string | null): void {
    useGenerationQueue.mockClear().mockReturnValue({ board: board({}) });
    render(
      wrapper({
        children: (
          <DeploymentProvider personal={company === null} company={company}>
            <QueueSummarySection />
          </DeploymentProvider>
        ),
      }),
    );
  }

  /** Scenario: The pages of a company (dashboard-companies-ae0685.feature) */
  it("asks for the owner's queue in the personal studio only", () => {
    renderSection("seguros-teste");
    expect(screen.queryByTestId("queue-summary-link")).toBeNull();
    expect(useGenerationQueue).not.toHaveBeenCalled();
    renderSection(null);
    expect(screen.getByTestId("queue-summary-link")).toBeVisible();
  });
});
