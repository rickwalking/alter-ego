import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { HTTP_STATUS } from "@/constants/api";
import { AUTH_LOGIN_REDIRECT_PARAM, HTTP_HEADER_HOST } from "@/constants/auth";
import { FORBIDDEN_PATH, PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { linkedLocale } from "@/i18n/language-link";
import { LOCALE_COOKIE, LOCALE_COOKIE_MAX_AGE } from "@/i18n/locale";
import {
  COMPANY_COOKIE,
  COMPANY_HEADER,
  GUEST_COMPANY,
} from "@/constants/studio-company";
import {
  companyRoute,
  isServedCompanyPage,
  studioHostRoute,
} from "@/lib/company-routes";
import {
  isPersonalDeployment,
  isStudioHost,
  servesCompany,
} from "@/lib/deployment";
import {
  isPublicRoute,
  isAuthRoute,
  isAdminRoute,
  isEditorDashboardRoute,
  isGuardedRoute,
  isLegacyEditorRoute,
  isStaticAsset,
  COOKIE_ACCESS_TOKEN,
  ROLES,
  clearAccessTokenCookie,
  verifyAccessToken,
  type AccessTokenPayload,
} from "@/modules/identity";

function loginRedirectUrl(request: NextRequest, returnPath?: string): URL {
  const loginUrl = new URL(PUBLIC_ROUTE_PATHS.LOGIN, request.url);
  if (returnPath && returnPath !== PUBLIC_ROUTE_PATHS.LOGIN) {
    loginUrl.searchParams.set(AUTH_LOGIN_REDIRECT_PARAM, returnPath);
  }
  return loginUrl;
}

function redirectWithClearedSession(
  request: NextRequest,
  returnPath?: string,
): NextResponse {
  const response = NextResponse.redirect(loginRedirectUrl(request, returnPath));
  clearAccessTokenCookie(response);
  return response;
}

/** No session cookie: auth pages render, everything else goes to login. */
function anonymousResponse(
  request: NextRequest,
  pathname: string,
): NextResponse {
  if (isAuthRoute(pathname)) {
    return NextResponse.next();
  }
  return NextResponse.redirect(loginRedirectUrl(request, pathname));
}

/** A cookie that no longer verifies: clear it (and re-login off auth pages). */
function invalidSessionResponse(
  request: NextRequest,
  pathname: string,
): NextResponse {
  if (!isAuthRoute(pathname)) {
    return redirectWithClearedSession(request, pathname);
  }
  const response = NextResponse.next();
  clearAccessTokenCookie(response);
  return response;
}

/** Admin pages need an admin; editor pages need an admin or an editor. */
function roleCanOpen(pathname: string, role: string): boolean {
  if (isAdminRoute(pathname) && role !== ROLES.ADMIN) {
    return false;
  }
  const editorOnly =
    isEditorDashboardRoute(pathname) || isLegacyEditorRoute(pathname);
  return !editorOnly || role === ROLES.ADMIN || role === ROLES.EDITOR;
}

/**
 * Where a role that cannot open a page goes. The create screen is the entry of
 * a company deployment, so there a viewer lands on the dashboard instead of in
 * a loop between the refusal page and its home link.
 */
function refusedRedirectPath(pathname: string): string {
  const companyEntry =
    pathname === DASHBOARD_ROUTES.CREATE && !isPersonalDeployment();
  return companyEntry ? DASHBOARD_ROUTES.HOME : FORBIDDEN_PATH;
}

/**
 * A signed-in user: skip login, enforce the role. The public chat never gets
 * here: public routes return before the session is read.
 */
function authenticatedResponse(
  request: NextRequest,
  pathname: string,
  role: string,
): NextResponse {
  if (isAuthRoute(pathname)) {
    return NextResponse.redirect(new URL(DASHBOARD_ROUTES.CHAT, request.url));
  }
  if (!roleCanOpen(pathname, role)) {
    return NextResponse.redirect(
      new URL(refusedRedirectPath(pathname), request.url),
    );
  }
  return NextResponse.next();
}

/**
 * On a company deployment, the answer for a page or file it does not have:
 * other pages lead to the create screen (or to login), other files are not found. Null for everything else, and always on the personal one.
 */
function companyResponse(request: NextRequest): NextResponse | null {
  if (isPersonalDeployment()) {
    return null;
  }
  const route = companyRoute(request.nextUrl.pathname);
  if (route === "missing") {
    return new NextResponse(null, { status: HTTP_STATUS.NOT_FOUND });
  }
  return route === "studio"
    ? NextResponse.redirect(new URL(DASHBOARD_ROUTES.CREATE, request.url))
    : null;
}

/**
 * A page open to everyone. A link that chooses the interface language sets the
 * language cookie twice: on the request, so this page already renders in it, and
 * on the response, so the browser remembers it. The switcher rewrites the
 * cookie in the browser, so it is not HttpOnly.
 */
function openResponse(request: NextRequest): NextResponse {
  const locale = linkedLocale(request.nextUrl);
  const forGuest = request.nextUrl.pathname === PUBLIC_ROUTE_PATHS.INVITATION;
  if (!locale && !forGuest) {
    return NextResponse.next();
  }
  if (locale) {
    request.cookies.set(LOCALE_COOKIE, locale);
  }
  const headers = new Headers(request.headers);
  if (forGuest) {
    headers.set(COMPANY_HEADER, GUEST_COMPANY);
  }
  const response = NextResponse.next({ request: { headers } });
  if (locale) {
    response.cookies.set(LOCALE_COOKIE, locale, {
      path: "/",
      maxAge: LOCALE_COOKIE_MAX_AGE,
      sameSite: "lax",
    });
  }
  return response;
}

/** A page of the company's studio; its other pages lead to the create screen. */
function studioResponse(request: NextRequest, company: string): NextResponse {
  if (!isServedCompanyPage(request.nextUrl.pathname)) {
    return NextResponse.redirect(new URL(DASHBOARD_ROUTES.CREATE, request.url));
  }
  const headers = new Headers(request.headers);
  headers.set(COMPANY_HEADER, company);
  return NextResponse.next({ request: { headers } });
}

/**
 * A company's own user always works as that company, whatever choice the
 * browser holds. When the company is no longer served here they get the
 * refusal page, never the owner's studio, and can still sign in as another user.
 */
function memberResponse(
  request: NextRequest,
  { role, company }: AccessTokenPayload,
): NextResponse | null {
  if (company === undefined) {
    return null;
  }
  const { pathname } = request.nextUrl;
  const served = servesCompany(company);
  if (!served && isAuthRoute(pathname)) {
    return NextResponse.next();
  }
  if (!served || !roleCanOpen(pathname, role)) {
    return NextResponse.redirect(new URL(FORBIDDEN_PATH, request.url));
  }
  return studioResponse(request, company);
}

/**
 * A signed-in user who brings a company choice. Only an administrator has one,
 * and only for a company this installation serves: any other choice is removed
 * and the page is the personal one. A company has a few pages; the others lead
 * to its create screen.
 */
function chosenCompanyResponse(
  request: NextRequest,
  role: string,
): NextResponse | null {
  const company = request.cookies.get(COMPANY_COOKIE)?.value;
  if (company === undefined) {
    return null;
  }
  const { pathname } = request.nextUrl;
  if (role !== ROLES.ADMIN || !servesCompany(company)) {
    const response = authenticatedResponse(request, pathname, role);
    response.cookies.set(COMPANY_COOKIE, "", { path: "/", maxAge: 0 });
    return response;
  }
  return studioResponse(request, company);
}

/**
 * Who opens a page of the studio's own address: a company's own user. Anyone
 * else signed in is refused, an administrator too, and may sign in as another user.
 */
async function studioSessionResponse(
  request: NextRequest,
): Promise<NextResponse> {
  const { pathname } = request.nextUrl;
  const token = request.cookies.get(COOKIE_ACCESS_TOKEN)?.value;
  if (!token) {
    return anonymousResponse(request, pathname);
  }
  const payload = await verifyAccessToken(token);
  if (!payload) {
    return invalidSessionResponse(request, pathname);
  }
  const member = memberResponse(request, payload);
  if (member) {
    return member;
  }
  return isAuthRoute(pathname)
    ? openResponse(request)
    : NextResponse.redirect(new URL(FORBIDDEN_PATH, request.url));
}

/** The answer of the studio's own address, which has none of the owner's site. */
async function studioHostResponse(request: NextRequest): Promise<NextResponse> {
  switch (studioHostRoute(request.nextUrl.pathname)) {
    case "open":
      return openResponse(request);
    case "missing":
      return new NextResponse(null, { status: HTTP_STATUS.NOT_FOUND });
    case "studio":
      return NextResponse.redirect(
        new URL(DASHBOARD_ROUTES.CREATE, request.url),
      );
    case "guarded":
      return studioSessionResponse(request);
  }
}

/** The answer of the owner's own address, or of a company's deployment. */
async function siteResponse(request: NextRequest): Promise<NextResponse> {
  const { pathname } = request.nextUrl;
  if (
    isPublicRoute(pathname) ||
    isStaticAsset(pathname) ||
    !isGuardedRoute(pathname)
  ) {
    return openResponse(request);
  }
  const token = request.cookies.get(COOKIE_ACCESS_TOKEN)?.value;
  if (!token) {
    return anonymousResponse(request, pathname);
  }
  const payload = await verifyAccessToken(token);
  if (!payload) {
    return invalidSessionResponse(request, pathname);
  }
  return (
    memberResponse(request, payload) ??
    chosenCompanyResponse(request, payload.role) ??
    authenticatedResponse(request, pathname, payload.role)
  );
}

export async function middleware(request: NextRequest) {
  const company = companyResponse(request);
  if (company) {
    return company;
  }
  return isStudioHost(request.headers.get(HTTP_HEADER_HOST))
    ? studioHostResponse(request)
    : siteResponse(request);
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|api/|ws/).*)"],
};
