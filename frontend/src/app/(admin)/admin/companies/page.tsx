import { studioAddress } from "@/lib/studio-address";
import { CompaniesPage } from "@/modules/studio-companies";

/** Every company with what it used today. */
export default function Page(): React.ReactElement {
  return <CompaniesPage studioAddress={studioAddress()} />;
}
