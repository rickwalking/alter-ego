import type { Metadata } from "next";
import { LinkedInReturn } from "@/modules/publishing";

export const metadata: Metadata = {
  title: "LinkedIn",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

interface ReturnPageProps {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

function one(value: string | string[] | undefined): string | null {
  return typeof value === "string" && value ? value : null;
}

/** Where LinkedIn sends a person back, with a code or without one. */
export default async function LinkedInReturnPage({
  searchParams,
}: Readonly<ReturnPageProps>): Promise<React.JSX.Element> {
  const { code, state } = await searchParams;
  return <LinkedInReturn code={one(code)} state={one(state)} />;
}
