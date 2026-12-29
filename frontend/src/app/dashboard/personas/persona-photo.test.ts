/** Gherkin: tests/features/persona-signs-ae0776.feature */
import { afterEach, describe, expect, it, vi } from "vitest";
import { squarePhoto } from "./persona-photo";

const FILE = new File(["x"], "ana.png", { type: "image/png" });

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("the photo of a persona", () => {
  // Scenario: A photo is kept square, and one that cannot be read is refused
  it("takes the middle of a wide photo", async () => {
    const photo = { width: 900, height: 500, close: vi.fn() };
    vi.stubGlobal("createImageBitmap", vi.fn().mockResolvedValue(photo));
    const paper = { fillRect: vi.fn(), drawImage: vi.fn(), fillStyle: "" };
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(
      paper as unknown as null,
    );
    vi.spyOn(HTMLCanvasElement.prototype, "toDataURL").mockReturnValue("data:");
    await expect(squarePhoto(FILE)).resolves.toBe("data:");
    const drawn = [photo, 200, 0, 500, 500, 0, 0, 640, 640];
    expect(paper.drawImage).toHaveBeenCalledWith(...drawn);
    expect(photo.close).toHaveBeenCalled();
  });

  it("fails without a canvas", async () => {
    const photo = { width: 10, height: 10, close: vi.fn() };
    vi.stubGlobal("createImageBitmap", vi.fn().mockResolvedValue(photo));
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
    await expect(squarePhoto(FILE)).rejects.toThrow("no canvas");
  });
});
