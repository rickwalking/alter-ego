/** Gherkin: tests/features/asked-pictures-ae0754.feature */
import { afterEach, expect, it, vi, type MockInstance } from "vitest";
import { smallerPhoto } from "./smaller-photo";

const drawImage = vi.fn();
let toBlob: MockInstance<HTMLCanvasElement["toBlob"]>;

/** The size of the last canvas that was written. */
function writtenSize(): number[] {
  const canvas = toBlob.mock.contexts.at(-1) as HTMLCanvasElement;
  return [canvas.width, canvas.height];
}

/** A browser that reads a photo of this size and writes canvases as asked. */
function browser(width: number, height: number, writes = true): void {
  vi.stubGlobal(
    "createImageBitmap",
    vi.fn(() => Promise.resolve({ width, height, close: vi.fn() })),
  );
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({
    drawImage,
  } as unknown as null);
  toBlob = vi.spyOn(HTMLCanvasElement.prototype, "toBlob");
  toBlob.mockImplementation((done, type) =>
    done(writes ? new Blob(["small"], { type }) : null),
  );
}

const photo = (type: string, content = "x"): File =>
  new File([content], "me", { type });

afterEach(() => {
  vi.unstubAllGlobals();
});

// Scenario: A large photo is sent
it.each([
  ["image/jpeg", "image/jpeg"],
  ["image/png", "image/webp"],
])("shrinks a photo until it just covers a slide: %s", async (from, to) => {
  browser(8000, 6000);
  const small = await smallerPhoto(photo(from));
  expect(small.type).toBe(to);
  expect(small.name).toBe("me");
  expect(writtenSize()).toEqual([3600, 2700]);
});

it("writes a small but heavy photo again in its own size", async () => {
  browser(1000, 1000);
  const heavy = photo("image/png", "x".repeat(2_000_001));
  expect(await smallerPhoto(heavy)).not.toBe(heavy);
  expect(writtenSize()).toEqual([1000, 1000]);
});

it("leaves a small photo as it is", async () => {
  browser(1000, 1000);
  const file = photo("image/jpeg");
  expect(await smallerPhoto(file)).toBe(file);
});

it("leaves a photo the browser cannot read or write", async () => {
  browser(8000, 6000, false);
  const file = photo("image/jpeg");
  expect(await smallerPhoto(file)).toBe(file);
  vi.stubGlobal(
    "createImageBitmap",
    vi.fn(() => Promise.reject(new Error("unknown format"))),
  );
  expect(await smallerPhoto(file)).toBe(file);
});
