import { describe, expect, it } from "vitest";
import {
  isDashboardRoute,
  isEditorDashboardRoute,
  isPublicRoute,
} from "@/constants/middleware";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";

describe("middleware route helpers", () => {
  describe("isPublicRoute", () => {
    // Scenario: Anonymous visitors are not redirected to login
    it("Then home, blog, carousels, and public chat are public", () => {
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.HOME)).toBe(true);
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.BLOG)).toBe(true);
      expect(isPublicRoute(`${PUBLIC_ROUTE_PATHS.BLOG}/my-post`)).toBe(true);
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.CAROUSELS)).toBe(true);
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.CAROUSEL_VIEWER("proj-1"))).toBe(
        true,
      );
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.CHAT)).toBe(true);
    });

    // Scenario: The return page needs no session cookie to open
    it("Then the return from LinkedIn is public, and nothing under /connect", () => {
      expect(isPublicRoute("/connect/linkedin")).toBe(true);
      expect(isPublicRoute("/connect")).toBe(false);
    });

    // Scenario: The privacy policy is public
    it("Then the privacy policy is public", () => {
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.PRIVACY)).toBe(true);
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.PRIVACY_EN)).toBe(true);
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.BOOK)).toBe(true);
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.PARTNERS)).toBe(true);
      expect(isPublicRoute(`${PUBLIC_ROUTE_PATHS.PRIVACY}/other`)).toBe(false);
    });

    it("Then the session-expired logout route is public (AE-0429)", () => {
      expect(isPublicRoute(PUBLIC_ROUTE_PATHS.LOGOUT)).toBe(true);
      expect(PUBLIC_ROUTE_PATHS.LOGOUT.startsWith("/api/")).toBe(false);
    });

    it("Then dashboard paths are not public", () => {
      expect(isPublicRoute(DASHBOARD_ROUTES.HOME)).toBe(false);
      expect(isPublicRoute(DASHBOARD_ROUTES.CREATE)).toBe(false);
    });
  });

  describe("isDashboardRoute", () => {
    it("Then dashboard prefix matches", () => {
      expect(isDashboardRoute(DASHBOARD_ROUTES.WORKFLOW)).toBe(true);
      expect(isDashboardRoute(PUBLIC_ROUTE_PATHS.CHAT)).toBe(false);
    });
  });

  describe("isEditorDashboardRoute", () => {
    it("Then chat and overview are not editor-only", () => {
      expect(isEditorDashboardRoute(DASHBOARD_ROUTES.CHAT)).toBe(false);
      expect(isEditorDashboardRoute(DASHBOARD_ROUTES.HOME)).toBe(false);
    });

    it("Then create and knowledge require editor", () => {
      expect(isEditorDashboardRoute(DASHBOARD_ROUTES.CREATE)).toBe(true);
      expect(isEditorDashboardRoute(DASHBOARD_ROUTES.KNOWLEDGE)).toBe(true);
    });
  });
});
