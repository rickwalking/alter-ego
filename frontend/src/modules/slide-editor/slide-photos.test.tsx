/** Gherkin: tests/features/real-photos-ae0765.feature */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import type { Backdrop } from "@/schemas/slide-look";
import type { FoundPhotos } from "@/schemas/slide-picture";
import { server } from "@/test/mocks/server";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { NEW_BACKDROP } from "./look-constants";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const KEPT = `${"a".repeat(32)}.webp`;
const PHOTOS = `*${API_ENDPOINTS.SLIDE_EDITOR_PHOTOS(EDITED_PROJECT)}`;
const UPLOAD = `*${API_ENDPOINTS.SLIDE_EDITOR_PICTURE_UPLOAD(EDITED_PROJECT)}`;
const CREDIT = {
  author: "Ana Reis",
  licence: "CC BY 4.0",
  page: "https://commons.wikimedia.org/wiki/File:Ada.jpg",
};
let api: SlideEditorApi;
let asked: unknown[];
let names: string[];
let found: FoundPhotos;

/** Each name has a print of its own. */
const print = (name: string): string =>
  Array.from({ length: 8 }, (_, at) =>
    (name.codePointAt(at) ?? 46).toString(16).repeat(4),
  ).join("");
const photo = (title: string, licence = CREDIT.licence) => ({
  source: "commons",
  title: `File:${title}.jpg`,
  name: `File:${title}.jpg`,
  print: print(title),
  small: "data:image/jpeg;base64,AA==",
  credit: { ...CREDIT, licence },
});
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const backdropOf = (index: number): Backdrop =>
  api.slides.find((slide) => slide.index === index)?.look.backdrop ??
  NEW_BACKDROP;
const saved = (change: Partial<Backdrop>, index = 1): Promise<void> =>
  waitFor(() => expect(backdropOf(index)).toMatchObject(change), PATIENT);

async function open(): Promise<void> {
  api.serve();
  server.use(
    http.get(PHOTOS, ({ request }) => {
      const { searchParams } = new URL(request.url);
      names.push(searchParams.get("name") ?? "");
      return HttpResponse.json(
        searchParams.get("after") === null
          ? found
          : { ...found, photos: [photo("Later")], after: null },
      );
    }),
    http.post(PHOTOS, async ({ request }) => {
      asked.push(await request.json());
      return HttpResponse.json({ picture: KEPT, credit: CREDIT });
    }),
    http.post(UPLOAD, () => HttpResponse.json({ picture: KEPT })),
  );
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await press("Look");
}

async function search(name: string): Promise<void> {
  await open();
  await userEvent.click(
    await screen.findByRole("button", { name: "Change the picture" }),
  );
  await press("Free photos");
  await userEvent.type(screen.getByLabelText("Who or what?"), `${name}{Enter}`);
}

beforeEach(() => {
  api = new SlideEditorApi();
  api.picturePlaces = [1, 2];
  asked = [];
  names = [];
  found = {
    photos: [photo("Ada"), photo("Ada 2", "Public domain")],
    after: "commons:24",
    sources: ["commons"],
    silent: [],
    asks_for_rights: false,
  };
});

// Scenario: A photo of a real person goes on the slide
it("puts a found photo on one slide, with its author", async () => {
  await search("  Ada Lovelace ");
  const results = await screen.findByRole("region", {
    name: "Photos of “Ada Lovelace”",
  });
  expect(names).toEqual(["Ada Lovelace"]);
  const link = await within(results).findByRole("link", { name: /^Ada: See/ });
  expect(link).toHaveAttribute("href", CREDIT.page);
  expect(link).toHaveTextContent("CC BY 4.0");
  expect(within(results).getByText("public domain")).toBeInTheDocument();
  expect(screen.queryByRole("checkbox")).toBeNull();
  await press("Show more photos");
  expect(
    await within(results).findByRole("link", { name: /^Later: See/ }),
  ).toBeInTheDocument();
  await press("Use the photo Ada, by Ana Reis");
  await saved({ picture: KEPT, credit: CREDIT });
  expect(asked).toEqual([
    { source: "commons", title: "File:Ada.jpg", rights_known: false },
  ]);
  expect(backdropOf(2).credit).toBeNull();
  await press("Undo");
  await saved({ picture: null, credit: null });
});

it("does not look for a single letter", async () => {
  await search("A");
  expect(screen.getByRole("button", { name: "Search" })).toBeDisabled();
  expect(names).toEqual([]);
});

// Scenario: The rights of the person on the photo in a company
it("asks a company about the rights first", async () => {
  found.asks_for_rights = true;
  await search("Ada");
  const use = await screen.findByRole("button", { name: /photo Ada, by/ });
  expect(use).toBeDisabled();
  await userEvent.click(screen.getByRole("checkbox", { name: /I understand/ }));
  await userEvent.click(use);
  await saved({ picture: KEPT });
  expect(asked).toEqual([
    { source: "commons", title: "File:Ada.jpg", rights_known: true },
  ]);
});

// Scenario: Nothing is found
it("says that no free photo was found", async () => {
  found = { ...found, photos: [], after: null, asks_for_rights: true };
  await search("Nobody");
  expect(await screen.findByText(/No free photo was found/)).toHaveTextContent(
    "“Nobody”",
  );
  expect(screen.queryByRole("checkbox")).toBeNull();
});

// Scenario: The library does not answer
it("can ask again when the library is busy", async () => {
  await open();
  const detail = { code: "photos_unreachable", slide_index: null, issues: [] };
  server.use(
    http.get(PHOTOS, () => HttpResponse.json({ detail }, { status: 422 }), {
      once: true,
    }),
  );
  await press("Change the picture");
  await press("Free photos");
  await userEvent.type(screen.getByLabelText("Who or what?"), "Ada");
  await press("Search");
  expect(await screen.findByRole("alert")).toHaveTextContent(/did not answer/);
  await press("Try again");
  expect(
    await screen.findByRole("button", { name: /photo Ada, by/ }),
  ).toBeEnabled();
});

it("explains a photo that is no longer free", async () => {
  await search("Ada");
  const detail = { code: "photo_not_free", slide_index: null, issues: [] };
  server.use(
    http.post(PHOTOS, () => HttpResponse.json({ detail }, { status: 422 })),
  );
  await userEvent.click(
    await screen.findByRole("button", { name: /photo Ada, by/ }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(/no longer be/);
  expect(backdropOf(1).picture).toBeNull();
});

const withPhoto = (): void => {
  api.slides = api.slides.map((slide) =>
    slide.index === 1
      ? {
          ...slide,
          look: {
            ...slide.look,
            backdrop: {
              ...NEW_BACKDROP,
              picture: "x",
              credit: CREDIT,
              blur: 5,
            },
          },
        }
      : slide,
  );
};

// Scenario: Another picture after a photo of others
it("forgets the author with the photo", async () => {
  withPhoto();
  await open();
  await userEvent.click(
    await screen.findByRole("button", { name: "Change the picture" }),
  );
  const file = new File(["x"], "me.png", { type: "image/png" });
  await userEvent.upload(screen.getByLabelText(/Send a picture/), file);
  await saved({ picture: KEPT, credit: null, blur: 5 });
});

// Scenario: The look on all slides with a photo of others
it("names no author on the other slides", async () => {
  withPhoto();
  await open();
  await press("Use on all slides");
  await saved({ blur: 5, picture: null, credit: null }, 2);
  expect(backdropOf(1).credit).toEqual(CREDIT);
});

/**
 * Gherkin: tests/features/company-create-design-ae0805.feature
 * Scenario: A company's slide without a picture takes a photo
 */
it("takes a photo, and no asked picture, where none is made", async () => {
  api.picturePlaces = [2];
  api.drawings = [1];
  await open();
  await screen.findByRole("button", { name: "Use a photo" });
  expect(
    screen.queryByRole("button", { name: /Ask for a new picture/ }),
  ).toBeNull();
  await press("Use a photo");
  const file = new File(["x"], "me.png", { type: "image/png" });
  await userEvent.upload(screen.getByLabelText(/Send a picture/), file);
  await saved({ picture: KEPT });
  await press("Back to the drawing");
  await saved({ picture: null });
});
