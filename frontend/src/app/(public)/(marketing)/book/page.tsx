import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { sharedPageMetadata } from "@/lib/page-metadata";
import { BookingView, loadBooking } from "./booking-view";

interface BookingPageProps {
  searchParams: Promise<{ service?: string | string[] }>;
}

/** Title, link preview and canonical URL of the booking page. */
export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("booking");
  return sharedPageMetadata({
    key: "book",
    path: PUBLIC_ROUTE_PATHS.BOOK,
    description: t("intro"),
  });
}

/**
 * The public booking page (`/book`): pick a service, then continue to the
 * scheduler. It is rendered on the server without a backend call, and stores
 * nothing.
 */
export default async function BookingPage({
  searchParams,
}: Readonly<BookingPageProps>): Promise<React.ReactElement> {
  const { service } = await searchParams;
  return <BookingView {...await loadBooking(service)} />;
}
