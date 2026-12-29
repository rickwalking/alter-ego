/** Gherkin: tests/features/persona-signs-ae0776.feature */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { PersonaCreatePayload, PersonaProfile } from "@/modules/persona";
import { renderWithProviders } from "@/test/utils";
import { PersonaForm } from "./persona-form";
import { squarePhoto } from "./persona-photo";

vi.mock("./persona-photo", () => ({ squarePhoto: vi.fn() }));

const PHOTO = "data:image/jpeg;base64,AAAA";
const ANA: PersonaProfile = {
  id: "a",
  name: "Ana",
  tone_attributes: { formal: 0.3, conversational: 0.8, humorous: 0.4 },
  writing_samples: [],
  forbidden_phrases: [],
  preferred_phrases: [],
  expertise_areas: [],
  created_at: "2026-12-28T00:00:00Z",
  updated_at: "2026-12-28T00:00:00Z",
  version: 1,
};
const onSave = vi.fn<(payload: PersonaCreatePayload) => Promise<void>>();

const show = (persona = ANA): void => {
  renderWithProviders(
    <PersonaForm persona={persona} onSave={onSave} onCancel={vi.fn()} />,
  );
};
const write = (name: string, value: string): void => {
  fireEvent.change(screen.getByRole("textbox", { name }), {
    target: { value },
  });
};
const save = (): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name: "Save changes" }));
const send = (): Promise<void> =>
  userEvent.upload(
    screen.getByLabelText("Choose a photo"),
    new File(["x"], "ana.png", { type: "image/png" }),
  );

beforeEach(() => {
  onSave.mockReset().mockResolvedValue();
});

describe("how a persona signs", () => {
  // Scenario: The persona page keeps how a persona signs
  it("saves the name, the handle and a closing sentence", async () => {
    show();
    write("Public name", " Ana Prado ");
    write("Profile handle", "@anaprado");
    write("To follow, in Portuguese", "Siga {handle}");
    await save();
    await waitFor(() => expect(onSave).toHaveBeenCalled());
    expect(onSave.mock.calls[0]?.[0].public_identity).toMatchObject({
      name: "Ana Prado",
      handle: "@anaprado",
      website: "",
      photo: null,
      closing: { pt: { follow: "Siga {handle}", send: "" } },
    });
  });

  it("opens with what is stored", () => {
    show({
      ...ANA,
      public_identity: {
        name: "Ana Prado",
        handle: "ana",
        website: "ana.com",
        photo: PHOTO,
        closing: { en: { send: "Send it" } },
      },
    });
    expect(screen.getByLabelText("Website (optional)")).toHaveValue("ana.com");
    expect(screen.getByLabelText("To send to someone, in English")).toHaveValue(
      "Send it",
    );
    expect(screen.getByAltText("Photo of the persona")).toHaveAttribute(
      "src",
      PHOTO,
    );
  });

  // Scenario: A photo is kept square, and one that cannot be read is refused
  it("shows a chosen photo and takes it away", async () => {
    vi.mocked(squarePhoto).mockResolvedValue(PHOTO);
    show();
    await send();
    expect(await screen.findByAltText("Photo of the persona")).toBeVisible();
    await userEvent.click(
      screen.getByRole("button", { name: "Remove the photo" }),
    );
    expect(screen.queryByAltText("Photo of the persona")).toBeNull();
  });

  // Scenario: A photo is kept square, and one that cannot be read is refused
  it("says when a file is no photo", async () => {
    vi.mocked(squarePhoto).mockRejectedValue(new Error("no photo"));
    show();
    await send();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This photo could not be read.",
    );
  });

  // Scenario: A handle nobody can have is refused
  it("does not save a handle with a space", async () => {
    show();
    write("Profile handle", "ana prado");
    await save();
    expect(await screen.findByText(/Check the signature/)).toBeVisible();
    expect(onSave).not.toHaveBeenCalled();
  });
});
