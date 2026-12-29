import type { Metadata } from "next";
import { pageMetadata } from "@/lib/page-metadata";
import { MeetTheTeam } from "./meet-the-team";

/** Page title for the introduction of the agents. */
export function generateMetadata(): Promise<Metadata> {
  return pageMetadata("meetTheTeam");
}

export default function MeetTheTeamPage(): React.ReactElement {
  return <MeetTheTeam />;
}
