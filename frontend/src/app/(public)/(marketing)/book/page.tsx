import type { Metadata } from "next";
import { pageMetadata } from "@/lib/page-metadata";
import { BookingView, loadBooking } from "./booking-view";

interface BookingPageProps {
  searchParams: Promise<{ service?: string | string[] }>;
}

/** Title and Open Graph tags of the booking page. */
export async function generateMetadata(): Promise<Metadata> {
  return pageMetadata("book");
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
