import type { FoundPhoto } from "@/schemas/slide-picture";

/** Of 256 signs: how many differ between two sizes of one photo. */
const ALIKE = 12;
/** With fewer signs a photo is nearly empty, and two such photos look alike. */
const ENOUGH = 32;

const signsOf = (print: string): bigint => BigInt(`0x${print}`);

function count(signs: bigint): number {
  return signs.toString(2).replaceAll("0", "").length;
}

/** Whether two prints are of the same photo, as the server tells it. */
function areOnePhoto(one: string, other: string): boolean {
  const [first, second] = [signsOf(one), signsOf(other)];
  if (Math.min(count(first), count(second)) < ENOUGH) {
    return first === second;
  }
  return count(first ^ second) <= ALIKE;
}

/** The photos, each once: a later answer may have one of an earlier again. */
export function eachOnce(photos: readonly FoundPhoto[]): FoundPhoto[] {
  const kept: FoundPhoto[] = [];
  for (const photo of photos) {
    if (!kept.some((other) => areOnePhoto(photo.print, other.print))) {
      kept.push(photo);
    }
  }
  return kept;
}
