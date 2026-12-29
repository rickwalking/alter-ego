/** Gherkin: tests/features/persona-signs-ae0776.feature */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import { NO_LOOK, type SlideSignature } from "@/schemas/slide-look";
import { server } from "@/test/mocks/server";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { cleaned, NOT_SIGNED } from "./lib/signature";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const PICTURE = `${"a".repeat(32)}.jpg`;
let api: SlideEditorApi;

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
}
const signature = (): HTMLElement =>
  screen.getByRole("region", { name: "Signature" });
const field = (name: string): HTMLElement =>
  within(signature()).getByRole("textbox", { name });
const press = (name: string): Promise<void> =>
  userEvent.click(within(signature()).getByRole("button", { name }));
const savedAs = (part: Partial<SlideSignature> | null): Promise<void> =>
  waitFor(
    () =>
      expect(api.slides[0]?.look.signature).toEqual(
        part && { ...NOT_SIGNED, ...part },
      ),
    PATIENT,
  );

beforeEach(() => {
  api = new SlideEditorApi();
  api.closing = 1;
});

describe("who signs the last slide", () => {
  // Scenario: The last slide can be signed otherwise in one carousel
  it("saves another name and brings the own one back", async () => {
    await open();
    expect(field("Name")).toHaveValue("Ana Prado");
    fireEvent.change(field("Name"), { target: { value: "Bia Reis" } });
    await savedAs({ name: "Bia Reis" });
    await press("Back to the persona's signature");
    await savedAs(null);
    expect(field("Name")).toHaveValue("Ana Prado");
  });

  // Scenario: The last slide can be signed otherwise in one carousel
  it("writes nothing when the own name is typed again", async () => {
    await open();
    fireEvent.change(field("Name"), { target: { value: "Bia" } });
    fireEvent.change(field("Name"), { target: { value: "Ana Prado" } });
    await savedAs(null);
  });

  // Scenario: Only the last slide has a signature
  it("offers none on another slide", async () => {
    api.closing = 2;
    await open();
    expect(screen.queryByRole("region", { name: "Signature" })).toBeNull();
  });

  // Scenario: A part can be left out
  it("saves an empty handle and no photo", async () => {
    api.signature = { ...api.signature, photo: true };
    await open();
    fireEvent.change(field("Profile handle"), { target: { value: "" } });
    await press("Remove the photo");
    await savedAs({ handle: "", photo: "none" });
    expect(signature()).toHaveTextContent("The slide has no photo.");
  });

  it("offers no website on a template that draws none", async () => {
    api.signature = { ...api.signature, website: null };
    await open();
    expect(
      within(signature()).queryByRole("textbox", { name: "Website" }),
    ).toBeNull();
  });

  it("keeps out what a handle or a website cannot have", () => {
    expect(cleaned("handle", "@ana prado!")).toBe("@anaprado");
    expect(cleaned("website", 'ana .com"')).toBe("ana.com");
    expect(cleaned("name", "Ana\nPrado")).toBe("AnaPrado");
  });

  // Scenario: The signature takes a photo of the carousel, never one that needs a credit
  it("saves a chosen photo", async () => {
    server.use(
      http.get(`*${API_ENDPOINTS.SLIDE_EDITOR_PICTURES(EDITED_PROJECT)}`, () =>
        HttpResponse.json({ groups: [], next_offset: null }),
      ),
      http.post(
        `*${API_ENDPOINTS.SLIDE_EDITOR_PICTURE_UPLOAD(EDITED_PROJECT)}`,
        () => HttpResponse.json({ picture: PICTURE, credit: null }),
      ),
    );
    await open();
    await press("Choose a photo");
    const dialog = await screen.findByRole("dialog");
    expect(
      within(dialog).queryByRole("button", { name: /real people/i }),
    ).toBeNull();
    const file = new File(["x"], "me.jpg", { type: "image/jpeg" });
    await userEvent.upload(
      dialog.querySelector<HTMLInputElement>('input[type="file"]')!,
      file,
    );
    await savedAs({ photo: PICTURE });
    expect(api.slides[1]?.look).toEqual(NO_LOOK);
  });
});
