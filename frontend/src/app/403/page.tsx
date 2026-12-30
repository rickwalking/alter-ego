import Link from "next/link";
import { getTranslations } from "next-intl/server";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

const REASON_PAUSED = "paused";

/** Why a page is closed to whoever is signed in, or that their company is paused. */
export default async function ForbiddenPage({
  searchParams,
}: Readonly<{
  searchParams: Promise<{ reason?: string | string[] }>;
}>): Promise<React.ReactElement> {
  const t = await getTranslations("auth");
  const paused = (await searchParams).reason === REASON_PAUSED;
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 px-4">
      <div className="text-center">
        {!paused && <p className="text-6xl font-bold text-gray-900">403</p>}
        <h1 className="mt-4 text-xl text-gray-600">
          {t(paused ? "pausedTitle" : "forbiddenTitle")}
        </h1>
        <p className="mt-2 text-sm text-gray-500">
          {t(paused ? "pausedDescription" : "forbiddenDescription")}
        </p>
        <Link
          href={paused ? PUBLIC_ROUTE_PATHS.LOGOUT : PUBLIC_ROUTE_PATHS.HOME}
          prefetch={false}
          className="mt-6 inline-block rounded-md bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:bg-primary-600"
        >
          {t(paused ? "signOut" : "goHome")}
        </Link>
      </div>
    </div>
  );
}
