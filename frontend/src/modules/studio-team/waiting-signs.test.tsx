import { act } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import { API_ENDPOINTS } from "@/constants/api";
import { deferred } from "@/test/deferred";
import en from "@/i18n/locales/en.json";
import { AutopilotDefaultSwitch, StudioTeamCard } from "./index";

const apiCall = vi.hoisted(() =>
  vi.fn<
    (url: string, schema: unknown, init?: RequestInit) => Promise<unknown>
  >(),
);
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall,
}));

const T = en.studioTeam.autopilot;
const NEVER = new Promise<never>(() => undefined);

describe("the team while it waits", () => {
  beforeEach(() => {
    apiCall.mockReset();
  });

  // Scenario: The first load shows the shape of the content
  it("shows the rows of the team", () => {
    apiCall.mockReturnValue(NEVER);
    render(<StudioTeamCard />);
    expect(screen.getByRole("status")).toHaveTextContent(en.studioLoading.team);
  });

  it("holds the place of the switch of the autopilot", () => {
    apiCall.mockReturnValue(NEVER);
    render(<AutopilotDefaultSwitch />);
    expect(screen.getByRole("status")).toHaveTextContent(
      en.studioLoading.autopilot,
    );
    expect(screen.queryByRole("switch")).not.toBeInTheDocument();
  });

  // Scenario: A failed load is not a loading sign
  it("says that the autopilot could not be read", async () => {
    apiCall.mockRejectedValue(new Error("down"));
    render(<AutopilotDefaultSwitch />);
    expect(await screen.findByRole("alert")).toHaveTextContent(T.loadFailed);
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  // Scenario: Pressing twice sends one request
  // Scenario: An error brings the button back
  it("closes the switch while it saves, and opens it after a failure", async () => {
    const pending = deferred<unknown>();
    const stored = (url: string): unknown =>
      url === API_ENDPOINTS.STUDIO_TEAM
        ? []
        : { is_on: false, is_allowed: true };
    apiCall.mockImplementation((url, _schema, init) =>
      init ? pending.promise : Promise.resolve(stored(url)),
    );
    render(<AutopilotDefaultSwitch />);
    const control = await screen.findByRole("switch");
    await act(async () => {
      fireEvent.click(control);
      await Promise.resolve();
    });
    await vi.waitFor(() =>
      expect(control).toHaveAttribute("aria-busy", "true"),
    );
    fireEvent.click(control);
    const saves = apiCall.mock.calls.filter(([, , init]) => init);
    expect(saves).toHaveLength(1);
    act(() => pending.reject(new Error("down")));
    expect(await screen.findByRole("alert")).toHaveTextContent(T.saveFailed);
    expect(control).toBeEnabled();
  });
});
