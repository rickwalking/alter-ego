import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { InstagramScheduleSection } from "./instagram-schedule-section";
import type { InstagramScheduleControls } from "@/modules/publishing/distribution/hooks/types";

/** Gherkin: tests/features/instagram-schedule-from-publish-page-ae0643.feature. */

vi.mock("next-intl", () => ({
  useTranslations:
    () =>
    (key: string, values?: Record<string, string>): string =>
      values ? `${key}:${Object.values(values).join("|")}` : key,
  useLocale: () => "pt-BR",
}));

const DAYS = [
  {
    day: "2026-12-10",
    label: "Qui 10/12",
    starred: false,
    times: [{ at: "2026-12-10T15:00:00Z", time: "12:00", reason: "padrão" }],
  },
  {
    day: "2026-12-11",
    label: "Sex 11/12",
    starred: true,
    times: [
      { at: "2026-12-11T21:00:00Z", time: "18:00", reason: "seguidores" },
    ],
  },
];

function controls(
  overrides: Partial<InstagramScheduleControls> = {},
): InstagramScheduleControls {
  return {
    scheduledAt: null,
    days: DAYS,
    loadingDays: false,
    pending: false,
    errorCode: null,
    openPicker: vi.fn(),
    schedule: vi.fn(() => Promise.resolve(true)),
    unschedule: vi.fn(() => Promise.resolve()),
    ...overrides,
  };
}

let current: InstagramScheduleControls;

beforeEach(() => {
  current = controls();
});

function openPicker(): void {
  fireEvent.click(screen.getByRole("button", { name: "schedule" }));
}

describe("InstagramScheduleSection (AE-0643)", () => {
  /** Scenario: Schedule a recommended slot */
  it("opens on the starred day and schedules a recommended time", async () => {
    render(<InstagramScheduleSection controls={current} />);
    openPicker();
    expect(current.openPicker).toHaveBeenCalledTimes(1);
    expect(
      screen.getByRole("button", { name: "Sex 11/12 ⭐" }),
    ).toHaveAttribute("aria-pressed", "true");
    fireEvent.click(
      screen.getByRole("button", { name: "timeLine:18:00|seguidores" }),
    );
    expect(current.schedule).toHaveBeenCalledWith("2026-12-11T21:00:00Z");
    await waitFor(() =>
      expect(
        screen.queryByRole("group", { name: "daysLabel" }),
      ).not.toBeInTheDocument(),
    );
  });

  /** Scenario: Schedule a recommended slot */
  it("shows another day's times when that day is picked", () => {
    render(<InstagramScheduleSection controls={current} />);
    openPicker();
    fireEvent.click(screen.getByRole("button", { name: "Qui 10/12" }));
    fireEvent.click(
      screen.getByRole("button", { name: "timeLine:12:00|padrão" }),
    );
    expect(current.schedule).toHaveBeenCalledWith("2026-12-10T15:00:00Z");
  });

  /** Scenario: Schedule another time */
  it("schedules a typed Brasília date and time", () => {
    render(<InstagramScheduleSection controls={current} />);
    openPicker();
    const confirm = screen.getByRole("button", { name: "confirmOther" });
    expect(confirm).toBeDisabled();
    fireEvent.change(screen.getByLabelText("otherDate"), {
      target: { value: "2026-12-12" },
    });
    fireEvent.change(screen.getByLabelText("otherTime"), {
      target: { value: "09:30" },
    });
    fireEvent.click(confirm);
    expect(current.schedule).toHaveBeenCalledWith("2026-12-12T12:30:00.000Z");
  });

  /** Scenario: A refused schedule says why */
  it("keeps the picker open and shows the refusal", async () => {
    current = controls({
      schedule: vi.fn(() => Promise.resolve(false)),
      errorCode: "schedule_time_past",
    });
    render(<InstagramScheduleSection controls={current} />);
    expect(screen.getByRole("alert")).toHaveTextContent("errorPast");
    openPicker();
    fireEvent.click(
      screen.getByRole("button", { name: "timeLine:18:00|seguidores" }),
    );
    await waitFor(() => expect(current.schedule).toHaveBeenCalled());
    expect(
      screen.getByRole("group", { name: "daysLabel" }),
    ).toBeInTheDocument();
  });

  /** Scenario: A refused schedule says why */
  it("falls back to a generic message for an unknown refusal", () => {
    render(
      <InstagramScheduleSection controls={controls({ errorCode: "boom" })} />,
    );
    expect(screen.getByRole("alert")).toHaveTextContent("errorGeneric");
  });

  /** Scenario: A scheduled carousel shows its time */
  it("shows the scheduled time with change and cancel", () => {
    current = controls({ scheduledAt: "2026-12-11T21:00:00Z" });
    render(<InstagramScheduleSection controls={current} />);
    expect(screen.getByRole("status")).toHaveTextContent("18:00");
    expect(screen.getByRole("button", { name: "change" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "cancel" }));
    expect(current.unschedule).toHaveBeenCalledTimes(1);
  });

  /** Scenario: Schedule a recommended slot */
  it("says it is loading and closes without scheduling", () => {
    render(
      <InstagramScheduleSection
        controls={controls({ days: [], loadingDays: true })}
      />,
    );
    openPicker();
    expect(screen.getByText("loading")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "close" }));
    expect(
      screen.getByRole("button", { name: "schedule" }),
    ).toBeInTheDocument();
  });

  /** Scenario: No schedule without the publish button */
  it("disables the actions while blocked", () => {
    current = controls({ scheduledAt: "2026-12-11T21:00:00Z" });
    render(<InstagramScheduleSection controls={current} blocked />);
    expect(screen.getByRole("button", { name: "change" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "cancel" })).toBeDisabled();
  });
});
