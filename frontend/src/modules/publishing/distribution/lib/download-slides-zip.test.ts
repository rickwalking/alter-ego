/** Gherkin: tests/features/beta-rehearsal-ae0659.feature */
import JSZip from "jszip";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  downloadSlidesZip,
  personalArchiveName,
  portableArchiveName,
} from "./download-slides-zip";

const saved: { name: string; blob: Blob | null } = { name: "", blob: null };

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve({ blob: () => Promise.resolve("image") })),
  );
  window.URL.createObjectURL = (blob: Blob) => {
    saved.blob = blob;
    return "blob:zip";
  };
  window.URL.revokeObjectURL = () => undefined;
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    saved.name = this.download;
  });
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("the downloaded images", () => {
  // Scenario: The downloaded images open on any computer
  it.each([
    ["Aviso enviado? O prazo começa?", "Aviso_enviado_O_prazo_começa"],
    ['Prazo: 30/120 dias "úteis".', "Prazo_30_120_dias_úteis"],
    ["???", "slides"],
    ["Um título simples", "Um_título_simples"],
  ])("names %s as %s", async (title, name) => {
    await downloadSlidesZip(["/1.jpg"], portableArchiveName(title));
    expect(saved.name).toBe(`${name}.zip`);
    if (!saved.blob) throw new Error("nothing was saved");
    const zip = await JSZip.loadAsync(saved.blob);
    expect(Object.keys(zip.files)).toEqual([`${name}/`, `${name}/slide_1.jpg`]);
  });

  // Scenario: The personal site names the images as before
  it.each([
    ["Aviso enviado? O prazo começa?", "Aviso_enviado?_O_prazo_começa?"],
    ["", "slides"],
  ])("keeps %s as %s on the personal site", (title, name) => {
    expect(personalArchiveName(title)).toBe(name);
  });
});
