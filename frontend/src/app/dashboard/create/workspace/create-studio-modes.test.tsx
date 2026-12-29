import { describe, expect, it, vi } from "vitest";
import { buildCarouselCreateRequest } from "@/app/dashboard/create/helpers";
import { INITIAL_CREATE_FORM_STATE } from "@/app/dashboard/create/types";
import { CONTENT_MODES } from "@/constants/create";
import { fireEvent, render, screen } from "@/test/utils";
import { CreateModeSection } from "./create-mode-section";

/** Gherkin: tests/features/studio-modes-ae0784.feature. */
const ADDED = [
  { name: /^Educational/, mode: CONTENT_MODES.EDUCATIONAL, needs: /source/ },
  { name: /^Story/, mode: CONTENT_MODES.STORY, needs: /brief/ },
  { name: /^Curiosities/, mode: CONTENT_MODES.CURIOSITIES, needs: /source/ },
] as const;

function renderModes(onChange = vi.fn()) {
  render(
    <CreateModeSection
      form={{ ...INITIAL_CREATE_FORM_STATE, contentMode: "pov" }}
      onChange={onChange}
      personas={[]}
      rubrics={[]}
    />,
  );
  return onChange;
}

describe("the modes of the personal studio", () => {
  // Scenario: The personal studio offers every mode
  it("offers six modes", () => {
    renderModes();
    expect(screen.getAllByRole("radio")).toHaveLength(6);
  });

  // Scenario: The personal studio offers every mode
  it.each(ADDED)("chooses $mode and says what it needs", (added) => {
    const onChange = renderModes();
    const option = screen.getByRole("radio", { name: added.name });
    expect(option).toHaveTextContent(added.needs);
    fireEvent.click(option);
    expect(onChange).toHaveBeenCalledWith({
      contentMode: added.mode,
      selectedTemplate: 0,
      imagePreset: "openai__flat_editorial",
    });
  });

  // Scenario: An added mode is sent with the persona and the style
  it.each(ADDED)("sends $mode with the persona and the style", ({ mode }) => {
    const request = buildCarouselCreateRequest({
      ...INITIAL_CREATE_FORM_STATE,
      contentMode: mode,
      topic: "The clock",
      audience: "Curious people",
      personaId: "p-1",
      theme: "cybersecurity",
      imagePreset: "openai__cinematic",
      povThesis: "left from another mode",
      hookAssetId: "photo-1",
    });
    expect(request).toMatchObject({
      content_mode: mode,
      persona_id: "p-1",
      theme: "cybersecurity",
      image_style: "cinematic",
    });
    expect(request).not.toHaveProperty("pov_thesis");
    expect(request).not.toHaveProperty("hook_asset_id");
  });
});
