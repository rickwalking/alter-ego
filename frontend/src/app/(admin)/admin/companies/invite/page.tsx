import { studioAddress } from "@/lib/studio-address";
import { InvitePage } from "@/modules/studio-companies";

/** Invite somebody to a studio of their own. */
export default function Page(): React.ReactElement {
  return <InvitePage studioAddress={studioAddress()} />;
}
