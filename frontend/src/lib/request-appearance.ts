import { cookies } from "next/headers";
import {
  APPEARANCE_COOKIE,
  appearanceOf,
  type Appearance,
} from "@/constants/theme";

/** The appearance chosen in this browser (server only). */
export async function getRequestAppearance(): Promise<Appearance> {
  const store = await cookies();
  return appearanceOf(store.get(APPEARANCE_COOKIE)?.value);
}
