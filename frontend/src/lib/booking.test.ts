/** Gherkin: tests/features/booking-page-ae0672.feature */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { schedulerLink, selectedService } from "./booking";

const REPO_ROOT = join(__dirname, "..", "..", "..");
const SETTING = "SCHEDULER_URL";
const LINK = "https://cal.com/someone/intro";

afterEach(() => vi.unstubAllEnvs());

describe("selectedService", () => {
  // Scenario: A link names a service
  it.each(["assessment", "sprint", "fractional", "partner"])(
    "selects %s",
    (id) => {
      expect(selectedService(id)).toBe(id);
    },
  );

  // Scenario: Unknown service
  it.each([
    undefined,
    "",
    "unsure",
    "Sprint",
    "constructor",
    "sprint ",
    ["sprint", "partner"],
  ])("selects Not sure yet for %j", (value) => {
    expect(selectedService(value)).toBe("unsure");
  });
});

describe("schedulerLink", () => {
  // Scenario: Service carried to the scheduler
  it("carries the service and nothing else", () => {
    vi.stubEnv(SETTING, ` ${LINK} `);
    expect(schedulerLink("sprint")).toBe(`${LINK}?service=sprint`);
    expect(schedulerLink("unsure")).toBe(`${LINK}?service=unsure`);
  });

  // Scenario: Service carried to the scheduler
  it("keeps the options of the configured link", () => {
    vi.stubEnv(SETTING, `${LINK}?duration=30&service=old`);
    expect(schedulerLink("partner")).toBe(
      `${LINK}?duration=30&service=partner`,
    );
  });

  it("accepts an address of a Cal.com organization", () => {
    vi.stubEnv(SETTING, "https://studio.cal.com/intro");
    expect(schedulerLink("sprint")).toBe(
      "https://studio.cal.com/intro?service=sprint",
    );
  });

  // Scenario: Scheduler link not configured
  it.each([
    undefined,
    "",
    "  ",
    "cal.com/someone",
    LINK.replace("https:", "http:"),
    "javascript:alert(1)",
    "https://calendly.com/someone",
    "https://cal.com.example.org/someone",
    "https://notcal.com/someone",
  ])("is null for the setting %j", (value) => {
    vi.stubEnv(SETTING, value);
    expect(schedulerLink("sprint")).toBeNull();
  });
});

describe("the scheduler setting", () => {
  // Scenario: The scheduler setting reaches production
  it("is written by the deploy and passed to the frontend container", () => {
    const deploy = readFileSync(
      join(REPO_ROOT, ".github/workflows/deploy.yml"),
      "utf8",
    );
    const compose = readFileSync(
      join(REPO_ROOT, "docker-compose.prod.yml"),
      "utf8",
    );
    const frontend = compose.slice(
      compose.indexOf("\n  frontend:"),
      compose.indexOf("\n  nginx:"),
    );
    expect(deploy).toContain(`${SETTING}=\${{ vars.${SETTING} }}`);
    expect(frontend).toContain(`${SETTING}: \${${SETTING}:-}`);
  });
});
