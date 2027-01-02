/** Gherkin: tests/features/loading-signs-editor-ae0769.feature */
import {
  act,
  fireEvent,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { delay, http, HttpResponse, type RequestHandler } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import type { PictureRequest } from "@/schemas/slide-picture";
import { held } from "@/test/held-answer";
import { server } from "@/test/mocks/server";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import type { SlidesStep } from "./types";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 9000 };
const LONG_TEST = 20_000;
const FAILED = 500;
const PICTURE = { reason: null, detail: "", low_voice: [] };
const REQUESTS = `*${API_ENDPOINTS.SLIDE_EDITOR_PICTURE_REQUESTS(EDITED_PROJECT)}`;
const DRAWING = `*${API_ENDPOINTS.SLIDE_EDITOR_DRAWING(EDITED_PROJECT, "pt")}`;
const VERSIONS = `*${API_ENDPOINTS.SLIDE_EDITOR_VERSIONS(EDITED_PROJECT)}`;
const FINISH = `*${API_ENDPOINTS.SLIDE_EDITOR_FINISH(EDITED_PROJECT)}`;
let api: SlideEditorApi;

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(button(name));
const thumb = (name: string): HTMLElement | null =>
  screen.queryByRole("button", { name });
const bar = (): HTMLElement => screen.getByRole("banner");
const saveSign = (): HTMLElement => within(bar()).getByRole("status");
const frame = (): HTMLIFrameElement =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/);
const page = (): Document => frame().contentDocument ?? new Document();

function show(step?: SlidesStep, ...instead: RequestHandler[]): void {
  api.serve();
  server.use(...instead);
  renderWithProviders(
    <SlideEditorPage
      projectId={EDITED_PROJECT}
      fontClassName="font"
      step={step}
    />,
  );
}

async function open(step?: SlidesStep): Promise<void> {
  show(step);
  await waitFor(() => expect(frame()).toBeInTheDocument());
}

const stepDrawing = (drawing: readonly number[]): SlidesStep => ({
  status: null,
  drawing,
  turn: "",
  onDecided: vi.fn(),
});

async function changeTitle(text: string): Promise<void> {
  if (!screen.queryByRole("textbox", { name: "Text" })) {
    await press(/^Title/);
  }
  fireEvent.change(screen.getByRole("textbox", { name: "Text" }), {
    target: { value: text },
  });
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("the saving sign", () => {
  // Scenario: Saving is seen in the bar
  // Scenario: The bar stays where it is
  it("moves while it saves and keeps its place", async () => {
    await open();
    expect(saveSign()).toHaveTextContent(/^All changes saved$/);
    const words = [...bar().querySelectorAll("[data-word]")].map((each) =>
      each.getAttribute("data-word"),
    );
    expect(words).toEqual(
      expect.arrayContaining(["All changes saved", "Saving…", "Not saved"]),
    );
    await changeTitle("Outro");
    expect(saveSign()).toHaveTextContent(/^Saving…$/);
    expect(bar().querySelector(".animate-spin")).not.toBeNull();
    await waitFor(
      () => expect(saveSign()).toHaveTextContent(/^All changes saved$/),
      PATIENT,
    );
    expect(bar().querySelector(".animate-spin")).toBeNull();
  });

  // Scenario: A change that is not saved
  it("says at once that a change is not saved", async () => {
    await open();
    api.instead.save = () => HttpResponse.error();
    await changeTitle("Sem rede");
    await waitFor(
      () => expect(saveSign()).toHaveTextContent(/^Not saved$/),
      PATIENT,
    );
    expect(saveSign().closest(".text-neon-red")).not.toBeNull();
    expect(bar().querySelector(".lucide-triangle-alert")).not.toBeNull();
  });
});

describe("slides that are being changed", () => {
  // Scenario: The slides are written again
  it("marks every slide while a run writes them", async () => {
    api.running = true;
    await open();
    expect(thumb("Slide 1: Updating")).not.toBeNull();
    expect(thumb("Slide 2: Updating")).not.toBeNull();
    expect(screen.getByText("Updating this slide")).toBeInTheDocument();
    expect(frame()).toBeInTheDocument();
  });

  // Scenario: Only the changed slides are made again
  // Scenario: Files that could not be made
  it("marks only the changed slide, until the files failed", async () => {
    api.stage = "finished";
    api.approveAll();
    await open();
    const files = held(() => HttpResponse.json({}, { status: FAILED }));
    server.use(http.post(FINISH, files.handler));
    await changeTitle("Outro");
    api.ownChanged = [1];
    await press(/^Save changes/);
    await waitFor(() => expect(thumb("Slide 1: Updating")).not.toBeNull());
    expect(thumb("Slide 2: Approved")).not.toBeNull();
    expect(screen.getByText("Updating this slide")).toBeInTheDocument();
    expect(button(/Save changes/)).toBeDisabled();
    files.release();
    await screen.findByText(/The files could not be made/);
    expect(thumb("Slide 1: Updating")).toBeNull();
    expect(screen.queryByText("Updating this slide")).toBeNull();
  });

  // Scenario: Files made again without named slides
  // Scenario: Files that could not be made
  it(
    "marks all slides while files are made, and none once they are missing",
    async () => {
      api.stage = "finished";
      api.approveAll();
      api.filesPending = true;
      api.files = "making";
      await open();
      expect(thumb("Slide 1: Updating")).not.toBeNull();
      expect(thumb("Slide 2: Updating")).not.toBeNull();
      api.files = "missing";
      await waitFor(
        () => expect(thumb("Slide 1: Approved")).not.toBeNull(),
        PATIENT,
      );
      expect(thumb("Slide 2: Approved")).not.toBeNull();
    },
    LONG_TEST,
  );

  it("does not mark files that are only owed", async () => {
    api.stage = "finished";
    api.approveAll();
    api.filesPending = true;
    await open();
    expect(thumb("Slide 1: Approved")).not.toBeNull();
  });

  // Scenario: A picture is drawn again over the earlier one
  it("marks the slide whose picture is drawn again", async () => {
    api.stage = "pictures";
    api.pictures = { state: "making", ...PICTURE };
    await open(stepDrawing([1]));
    expect(thumb("Slide 1: Drawing")).not.toBeNull();
    expect(thumb("Slide 2: Draft")).not.toBeNull();
    expect(screen.getByText("Drawing the picture again")).toBeInTheDocument();
  });

  it("marks all slides while it is not said which is drawn", async () => {
    api.stage = "pictures";
    api.pictures = { state: "starting", ...PICTURE };
    await open();
    expect(thumb("Slide 1: Drawing")).not.toBeNull();
    expect(thumb("Slide 2: Drawing")).not.toBeNull();
  });

  it("leaves a slide without a picture its own words", async () => {
    api.stage = "pictures";
    api.pictures = { state: "making", ...PICTURE };
    api.withoutPicture = [1];
    await open();
    expect(thumb("Slide 1: In line")).not.toBeNull();
    expect(thumb("Slide 2: Draft")).not.toBeNull();
    expect(screen.queryByText("Drawing the picture again")).toBeNull();
  });

  // Scenario: A picture the person asked for is being drawn
  it(
    "marks the slide a picture was asked for, also with the panel closed",
    async () => {
      const wish: PictureRequest = {
        id: "one",
        slide_index: 1,
        state: "drawing",
        wish: "a padlock",
        style: "cinematic",
        said: "",
        problem: null,
        picture: null,
        small: null,
      };
      api.picturePlaces = [1, 2];
      api.requested = { ...api.requested, requests: [wish] };
      await open();
      expect(thumb("Slide 1: Draft")).not.toBeNull();
      await press("Look");
      await waitFor(() => expect(thumb("Slide 1: Drawing")).not.toBeNull());
      await press("Texts");
      expect(thumb("Slide 1: Drawing")).not.toBeNull();
      expect(thumb("Slide 2: Draft")).not.toBeNull();
      api.requested = {
        ...api.requested,
        requests: [{ ...wish, state: "failed", problem: "failed" }],
      };
      await waitFor(
        () => expect(thumb("Slide 1: Draft")).not.toBeNull(),
        PATIENT,
      );
    },
    LONG_TEST,
  );
});

describe("what is not there yet", () => {
  // Scenario: The editor opens
  // Scenario: Less motion
  it("shows the shape of the editor, standing still when asked", async () => {
    show();
    const shape = screen.getByRole("status");
    expect(shape).toHaveTextContent("Opening the slides");
    expect(shape).toHaveClass(
      "motion-reduce:[&_.animate-pulse]:animate-none",
      "motion-reduce:[&_.animate-spin]:animate-none",
    );
    expect(shape.querySelectorAll(".animate-pulse").length).toBeGreaterThan(5);
    await waitFor(() => expect(frame()).toBeInTheDocument());
    expect(screen.queryByText("Opening the slides")).toBeNull();
    expect(
      bar().closest(
        ".motion-reduce\\:\\[\\&_\\.animate-spin\\]\\:animate-none",
      ),
    ).not.toBeNull();
  });

  // Scenario: The editor opens
  it("keeps the places of slides that are not drawn yet", async () => {
    const drawing = held(() => HttpResponse.json({}, { status: FAILED }));
    show(undefined, http.get(DRAWING, drawing.handler));
    const rail = await screen.findByRole("navigation", { name: "Slides" });
    expect(rail.querySelectorAll(".animate-pulse")).toHaveLength(2);
    drawing.release();
    await screen.findByText("The slide could not be drawn.");
    expect(rail.querySelectorAll(".animate-pulse")).toHaveLength(0);
  });

  /** The slide with a picture that has an address, as the API draws it. */
  async function openWithPicture(): Promise<HTMLImageElement> {
    api.picturePlaces = [1];
    const parser = new DOMParser();
    const parse = parser.parseFromString.bind(parser);
    vi.spyOn(DOMParser.prototype, "parseFromString").mockImplementation(
      (text, type) =>
        parse(
          text.replaceAll('<img alt="">', '<img alt="" src="/one.jpg">'),
          type,
        ),
    );
    await open();
    vi.restoreAllMocks();
    fireEvent.load(frame());
    await waitFor(() => expect(page().images).toHaveLength(1));
    const [picture] = page().images;
    if (!picture) {
      throw new Error("The slide has no picture");
    }
    return picture;
  }

  // Scenario: A picture on a slide is still downloading
  it("marks the place of a picture until it arrives", async () => {
    const picture = await openWithPicture();
    expect(picture).toHaveAttribute("data-coming");
    fireEvent.load(picture);
    expect(picture).not.toHaveAttribute("data-coming");
    expect(screen.queryByText(/did not load/)).toBeNull();
  });

  // Scenario: A picture on a slide cannot be loaded
  it("says that a picture did not load", async () => {
    const picture = await openWithPicture();
    fireEvent.error(picture);
    expect(picture).not.toHaveAttribute("data-coming");
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The picture of this slide did not load",
    );
  });
});

describe("buttons that start work", () => {
  // Scenario: Reading the versions
  // Scenario: A button that started its work
  it("shows the list and the version being read", async () => {
    api.versions = [1, 2].map((number) => ({
      number,
      kind: "edit",
      saved_at: `2026-12-25T10:0${String(number)}:00Z`,
      saved_by: "Ana",
      slides: api.slides,
    }));
    await open();
    const reading = held(() => HttpResponse.json({}, { status: FAILED }));
    const list = held(() => HttpResponse.json(api.versions));
    server.use(
      http.get(VERSIONS, list.handler),
      http.get(`${VERSIONS}/1`, reading.handler),
    );
    await press("Versions");
    expect(screen.getByText("Reading the versions")).toBeInTheDocument();
    list.release();
    const [first, second] = await screen.findAllByRole("button", {
      name: /^See the version/,
    });
    expect(screen.queryByText("Reading the versions")).toBeNull();
    await userEvent.click(first!);
    expect(first).toHaveAttribute("aria-busy", "true");
    expect(first).toBeDisabled();
    expect(second).toBeDisabled();
    expect(second).not.toHaveAttribute("aria-busy", "true");
    reading.release();
    await screen.findByText(/could not be read/);
    expect(second).toBeEnabled();
  });

  // Scenario: A button that started its work
  it.each([
    ["Load the newer slides", "Put my changes on top"],
    ["Put my changes on top", "Load the newer slides"],
  ])("shows that it does this: %s", async (pressed, other) => {
    await open();
    api.saveElsewhere(1, "Dela");
    await changeTitle("Meu");
    await screen.findByText(/Someone else changed/, {}, PATIENT);
    server.use(
      http.get(
        `*${API_ENDPOINTS.SLIDE_EDITOR(EDITED_PROJECT)}`,
        async () => {
          await delay(100);
          return HttpResponse.json(api.state());
        },
        { once: true },
      ),
    );
    await press(pressed);
    const isBusy = button(new RegExp(pressed));
    expect(isBusy).toHaveAttribute("aria-busy", "true");
    expect(isBusy).toBeDisabled();
    expect(button(other)).toBeDisabled();
    await waitFor(
      () => expect(screen.queryByText(/Someone else changed/)).toBeNull(),
      PATIENT,
    );
  });

  it("keeps the place of the way to ask for a picture", async () => {
    api.picturePlaces = [1];
    const asked = held(() => HttpResponse.json(api.requested));
    show(undefined, http.get(REQUESTS, asked.handler));
    await waitFor(() => expect(frame()).toBeInTheDocument());
    await press("Look");
    expect(
      await screen.findByText("Reading the picture requests"),
    ).toBeInTheDocument();
    act(() => asked.release());
    expect(
      await screen.findByRole("button", { name: "Ask for a new picture" }),
    ).toBeEnabled();
  });
});
