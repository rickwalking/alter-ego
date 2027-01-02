/** Gherkin: tests/features/slide-pictures-ae0752.feature, picture-dialog-ae0768.feature,
 * photo-for-drawing-ae0774.feature */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import type { SlideLook } from "@/schemas/slide-look";
import type { PictureChoices } from "@/schemas/slide-picture";
import { server } from "@/test/mocks/server";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { NEW_BACKDROP } from "./look-constants";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const KEPT = `${"a".repeat(32)}.jpg`;
const SMALL = "data:image/webp;base64,UklGRg==";
const CHOICES = `*${API_ENDPOINTS.SLIDE_EDITOR_PICTURE_KEEP(EDITED_PROJECT)}`;
const UPLOAD = `*${API_ENDPOINTS.SLIDE_EDITOR_PICTURE_UPLOAD(EDITED_PROJECT)}`;
let api: SlideEditorApi;
let asked: unknown[];

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(button(name));
const lookOf = (index: number): SlideLook | undefined =>
  api.slides.find((slide) => slide.index === index)?.look;
const savedPicture = (picture: string | null, index = 1): Promise<void> =>
  waitFor(
    () =>
      expect(lookOf(index)?.backdrop ?? NEW_BACKDROP).toMatchObject({
        picture,
      }),
    PATIENT,
  );

function group(title: string | null, id: string | null, names: string[]) {
  return {
    title,
    pictures: names.map((name) => ({ carousel_id: id, name, small: SMALL })),
  };
}

function answers(url: string): PictureChoices {
  const { searchParams } = new URL(url);
  if (searchParams.get("source") === "photos") {
    return { groups: [], next_offset: null };
  }
  if (searchParams.get("source") === "covers") {
    return searchParams.get("offset") === "0"
      ? { groups: [group(null, null, ["c1", "c2"])], next_offset: 24 }
      : { groups: [group(null, null, ["c3"])], next_offset: null };
  }
  if (searchParams.get("source") === "this_carousel") {
    const names = [`chosen/${KEPT}`, "slide_1.jpg", "slide_2.jpg"];
    return {
      groups: [group("Seguro de vida", EDITED_PROJECT, names)],
      next_offset: null,
    };
  }
  return searchParams.get("offset") === "0"
    ? { groups: [group("**Herança**", "two", ["slide_1.jpg"])], next_offset: 7 }
    : {
        groups: [group("Viagem", "three", ["slide_4.jpg"])],
        next_offset: null,
      };
}

async function open(): Promise<void> {
  api.serve();
  server.use(
    http.get(CHOICES, ({ request }) => HttpResponse.json(answers(request.url))),
    http.post(CHOICES, async ({ request }) => {
      asked.push(await request.json());
      return HttpResponse.json({ picture: KEPT });
    }),
    http.post(UPLOAD, () => HttpResponse.json({ picture: KEPT })),
  );
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await press("Look");
}

async function openDialog(): Promise<HTMLElement> {
  await open();
  await userEvent.click(
    await screen.findByRole("button", { name: "Change the picture" }),
  );
  return screen.getByRole("dialog", { name: "Picture of slide 1" });
}

beforeEach(() => {
  api = new SlideEditorApi();
  api.picturePlaces = [1, 2];
  asked = [];
});

// Scenario: A picture of this carousel
it("puts a picture of this carousel on one slide, seen whole", async () => {
  const { slides } = api;
  api.slides = slides.map((slide) => ({
    ...slide,
    look: {
      ...slide.look,
      backdrop: { ...NEW_BACKDROP, zoom: 180, focus_x: 10, saturation: 0 },
    },
  }));
  const dialog = await openDialog();
  await userEvent.click(
    await within(dialog).findByRole("button", { name: "Use picture 3" }),
  );
  await savedPicture(KEPT);
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(asked).toEqual([{ carousel_id: EDITED_PROJECT, name: "slide_2.jpg" }]);
  expect(lookOf(1)?.backdrop).toEqual({
    ...NEW_BACKDROP,
    saturation: 0,
    picture: KEPT,
  });
  expect(lookOf(2)?.backdrop?.picture).toBeNull();
  await press("Undo");
  await savedPicture(null);
  expect(lookOf(1)?.backdrop?.zoom).toBe(180);
});

// Scenario: Pictures of other carousels
it("shows other carousels by title, and more on request", async () => {
  const dialog = await openDialog();
  await press("Other carousels");
  expect(
    await within(dialog).findByRole("region", { name: "Herança" }),
  ).toBeInTheDocument();
  await press("Show more carousels");
  const second = await within(dialog).findByRole("region", { name: "Viagem" });
  expect(within(dialog).getByText("Herança")).toBeInTheDocument();
  await waitFor(() =>
    expect(
      screen.queryByRole("button", { name: "Show more carousels" }),
    ).toBeNull(),
  );
  await userEvent.click(within(second).getByRole("button"));
  await savedPicture(KEPT);
  expect(asked).toEqual([{ carousel_id: "three", name: "slide_4.jpg" }]);
});

it("says that no photo is kept", async () => {
  await openDialog();
  await press("My photos");
  expect(await screen.findByText(/No photo is kept here/)).toBeInTheDocument();
});

// Scenario: The generated covers
it("shows the generated covers together and puts one on the slide", async () => {
  const dialog = await openDialog();
  await press("Generated covers");
  await press("Show more covers");
  const last = await within(dialog).findByRole("button", {
    name: "Use picture 3",
  });
  const place = within(dialog).getByRole("region", {
    name: "Generated covers",
  });
  expect(within(place).getAllByRole("button")).toHaveLength(3);
  await userEvent.click(last);
  await savedPicture(KEPT);
  expect(asked).toEqual([{ carousel_id: null, name: "c3" }]);
  expect(lookOf(2)?.backdrop ?? NEW_BACKDROP).toMatchObject({ picture: null });
});

// Scenario: No cover was generated yet
it("says that no cover was generated yet", async () => {
  await openDialog();
  server.use(
    http.get(CHOICES, () =>
      HttpResponse.json({ groups: [], next_offset: null }),
    ),
  );
  await press("Generated covers");
  expect(await screen.findByText(/No cover was generated/)).toBeVisible();
});

// Scenario: The pictures are on their way
it("holds the places of pictures that are on their way", async () => {
  await openDialog();
  let answer = (): void => undefined;
  const waiting = new Promise<void>((resolve) => {
    answer = resolve;
  });
  server.use(
    http.get(CHOICES, async ({ request }) => {
      await waiting;
      return HttpResponse.json(answers(request.url));
    }),
  );
  await press("Generated covers");
  expect(await screen.findByText("Reading the pictures…")).toBeInTheDocument();
  answer();
  await waitFor(() =>
    expect(screen.queryByText("Reading the pictures…")).toBeNull(),
  );
});

// Scenario: A picture from the computer
it("puts a sent picture on the slide", async () => {
  await openDialog();
  const file = new File(["x"], "me.png", { type: "image/png" });
  await userEvent.upload(screen.getByLabelText(/Send a picture/), file);
  await savedPicture(KEPT);
});

it.each([
  [400, "creator_asset_truncated", /not a picture that can be used/],
  [400, "creator_asset_too_large", /too large/],
  [413, null, /too large/],
  [429, null, /Wait a minute/],
  [404, null, /no longer there/],
  [500, null, /could not be used/],
])("explains a refusal: %s %s", async (status, detail, words) => {
  await openDialog();
  server.use(
    http.post(UPLOAD, () => HttpResponse.json({ detail }, { status })),
  );
  const file = new File(["x"], "me.png", { type: "image/png" });
  await userEvent.upload(screen.getByLabelText(/Send a picture/), file);
  expect(await screen.findByRole("alert")).toHaveTextContent(words);
  expect(lookOf(1)?.backdrop).toBeNull();
});

// Scenario: Back to the original picture
it("goes back to the original picture and keeps the filter", async () => {
  api.slides = api.slides.map((slide) => ({
    ...slide,
    look: {
      ...slide.look,
      backdrop: { ...NEW_BACKDROP, picture: KEPT, saturation: 0, zoom: 150 },
    },
  }));
  const dialog = await openDialog();
  expect(
    await within(dialog).findByRole("button", { name: "Use picture 1" }),
  ).toHaveAttribute("aria-pressed", "true");
  await userEvent.click(
    within(dialog).getAllByRole("button", { name: "Close" })[0]!,
  );
  await press("Back to the original picture");
  await savedPicture(null);
  expect(lookOf(1)?.backdrop).toEqual({ ...NEW_BACKDROP, saturation: 0 });
  expect(lookOf(2)?.backdrop?.picture).toBe(KEPT);
});

/** company-rubrics-ae0816.feature, Scenario: A chosen cover photo is taken off in the editor */
it("does not promise an original picture where none was made", async () => {
  api.withoutOwnPicture = [1];
  api.slides = api.slides.map((slide) => ({
    ...slide,
    look: { ...slide.look, backdrop: { ...NEW_BACKDROP, picture: KEPT } },
  }));
  await open();
  const takeOff = await screen.findByRole("button", {
    name: "Take the photo off",
  });
  expect(takeOff).toHaveAccessibleDescription(
    /no picture.*ask for a new picture or choose another/,
  );
  expect(button("Change the picture")).toBeInTheDocument();
  expect(screen.queryByText("Back to the original picture")).toBeNull();
  await userEvent.click(takeOff);
  await savedPicture(null);
  expect(
    screen.queryByRole("button", { name: "Take the photo off" }),
  ).toBeNull();
  fireEvent.click(button(/^Slide 2/));
  expect(
    await screen.findByRole("button", { name: "Back to the original picture" }),
  ).toBeInTheDocument();
});

// Scenario: No place for a picture
it("offers no picture where the slide shows none", async () => {
  api.picturePlaces = [2];
  await open();
  expect(button("Black and white")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /Change the/ })).toBeNull();
  fireEvent.click(button(/^Slide 2/));
  expect(
    await screen.findByRole("button", { name: "Change the picture" }),
  ).toBeInTheDocument();
});

it("offers no picture while they are being made", async () => {
  api.pictures = { ...api.pictures, state: "making" };
  await open();
  expect(screen.queryByRole("button", { name: /Change the/ })).toBeNull();
});

// Scenario: The pictures cannot be read
it("can ask again when the list does not come", async () => {
  const dialog = await openDialog();
  server.use(
    http.get(CHOICES, () => HttpResponse.json({}, { status: 500 }), {
      once: true,
    }),
  );
  await press("Other carousels");
  expect(
    await screen.findByText("The pictures could not be read."),
  ).toBeInTheDocument();
  await press("Try again");
  expect(
    await within(dialog).findByRole("region", { name: "Herança" }),
  ).toBeInTheDocument();
});

// Scenario: The look on all slides
it("leaves each slide its own picture when a look goes on all", async () => {
  const own = `${"b".repeat(32)}.webp`;
  api.slides = api.slides.map((slide) => ({
    ...slide,
    look: {
      ...slide.look,
      backdrop: {
        ...NEW_BACKDROP,
        picture: slide.index === 1 ? KEPT : own,
        saturation: slide.index === 1 ? 0 : 100,
      },
    },
  }));
  await open();
  await press("Use on all slides");
  await waitFor(() => expect(lookOf(2)?.backdrop?.saturation).toBe(0), PATIENT);
  expect(lookOf(2)?.backdrop?.picture).toBe(own);
});

function drawObjects(): void {
  api.backgrounds = false;
  api.picturePlaces = [];
  api.drawings = [1];
}

// Scenario: A photo in the place of a drawing
// Scenario: Back to the drawing
it("puts a photo in the place of a drawing, and takes the drawing back", async () => {
  drawObjects();
  await open();
  await userEvent.click(
    await screen.findByRole("button", { name: "Use a photo" }),
  );
  expect(screen.queryByRole("slider", { name: "Zoom" })).toBeNull();
  const dialog = screen.getByRole("dialog", { name: "Picture of slide 1" });
  await userEvent.click(
    await within(dialog).findByRole("button", { name: "Use picture 2" }),
  );
  await savedPicture(KEPT);
  expect(lookOf(2)?.backdrop ?? NEW_BACKDROP).toMatchObject({ picture: null });
  expect(button("Change the photo")).toBeEnabled();
  expect(screen.queryByRole("button", { name: "Gradient" })).toBeNull();
  fireEvent.change(screen.getByRole("slider", { name: "Zoom" }), {
    target: { value: "150" },
  });
  await waitFor(() => expect(lookOf(1)?.backdrop?.zoom).toBe(150), PATIENT);
  await press("Back to the drawing");
  await savedPicture(null);
  expect(lookOf(1)?.backdrop).toBeNull();
  expect(button("Use a photo")).toBeEnabled();
});

// Scenario: A slide without a drawing
it("offers no photo where the template draws no object", async () => {
  drawObjects();
  api.drawings = [2];
  await open();
  await screen.findByLabelText("Slide background");
  expect(screen.queryByRole("button", { name: "Use a photo" })).toBeNull();
});
