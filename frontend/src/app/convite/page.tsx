import type { Metadata } from "next";
import { pageMetadata } from "@/lib/page-metadata";
import { GuestPage } from "@/modules/studio-companies";

/** The link is for one person: no search engine keeps the page. */
export async function generateMetadata(): Promise<Metadata> {
  const { title } = await pageMetadata("invitation");
  return { title, robots: { index: false, follow: false } };
}

/** An invited person sets their studio up here. */
export default function Page(): React.ReactElement {
  return <GuestPage />;
}
