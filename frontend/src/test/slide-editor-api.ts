import { http, HttpResponse } from "msw";
import { API_ENDPOINTS } from "@/constants/api";
import type {
  SlideEditorState,
  SlideFont,
  SlideIcon,
  SlideIssue,
  SlidePictures,
  SlideVersionSlides,
  SlideWork,
} from "@/schemas/slide-editor";
import { NO_LOOK } from "@/schemas/slide-look";
import type { PictureRequests } from "@/schemas/slide-picture";
import { server } from "./mocks/server";

export const EDITED_PROJECT = "550e8400-e29b-41d4-a716-446655440000";
const LONGEST_TITLE = 30;
const LIMIT = {
  max_characters: LONGEST_TITLE,
  max_lines: null,
  max_words: null,
  min_words: null,
};
const LONGEST_LABEL = 18;
/** A text with a limit on every slide: the title, and the label of each point. */
const LIMITS = Object.fromEntries([
  ["heading", LIMIT],
  ...[0, 1, 2, 3].map((at) => [
    `summary_points[${at}].label`,
    { ...LIMIT, max_characters: LONGEST_LABEL },
  ]),
]) as Record<string, typeof LIMIT>;
/** Who writes in the studio of the tests. */
const WRITER = {
  role: "writing",
  name: "Bia",
  default_name: "Lia",
  way_of_working: "",
  takes_instructions: true,
};

interface RewordRequest {
  revision: number;
  based_on: string;
  slide_index: number;
  language: string;
  path: string;
  selection: { start: number; end: number; words: string };
  wish: string;
  feedback: string;
}

const HELD = 422;
const CONFLICT = 409;

function slide(index: number, title: string): SlideWork {
  return {
    index,
    texts: {
      pt: {
        heading: title,
        body: "Um **fato** curto.",
        "actions[0].title": "",
      },
      en: { heading: `${title} EN`, body: "A <strong>short</strong> fact." },
    },
    sizes: {},
    approved: false,
    look: NO_LOOK,
    lists: {},
  };
}

function tooLong(slides: SlideWork[]): SlideIssue[] {
  return slides
    .filter((one) => (one.texts.pt?.heading ?? "").length > LONGEST_TITLE)
    .map(({ index }) => ({
      code: "slop_cliche",
      message: 'Generic: "descubra tudo". Say it.',
      slide_index: index,
      locale: "pt",
      field: "heading",
      blocking: true,
    }));
}

const address = (family: string): string =>
  `https://fonts.googleapis.com/css2?family=${family}&display=block`;

/** Two of the families a person can choose: one with every form, one with a single weight. */
export const FONTS: SlideFont[] = [
  {
    name: "Inter",
    lightest: 100,
    heaviest: 900,
    italic: true,
    address: address("Inter:ital,wght@0,100..900;1,100..900"),
  },
  {
    name: "Anton",
    lightest: 400,
    heaviest: 400,
    italic: false,
    address: address("Anton"),
  },
];

/** Three of the icons a point can have. */
export const ICONS: SlideIcon[] = ["circle-check", "eye", "rocket"].map(
  (name) => ({ name, drawing: `<svg viewBox="0 0 24 24" id="${name}"></svg>` }),
);

/** The editor's API with one draft, as strict about revisions and approvals. */
export class SlideEditorApi {
  revision = 1;
  basedOn = "first";
  slides = [slide(1, "Quem recebe"), slide(2, "O que a lei diz")];
  versions: SlideVersionSlides[] = [];
  stage: SlideEditorState["stage"] = "review";
  languages = ["pt", "en"];
  running = false;
  pictures: SlidePictures = {
    state: "ready",
    reason: null,
    detail: "",
    low_voice: [],
  };
  /** How often the pictures were asked for. */
  picturesAsked = 0;
  changed = false;
  filesPending = false;
  files: SlideEditorState["files"] = null;
  textsFinal = false;
  onInstagram = false;
  /** The published Portuguese texts, by slide. */
  published: Record<number, Record<string, string>> = {};
  /** Slides the files do not show as they are saved. */
  ownChanged: number[] = [];
  withoutPicture: number[] = [];
  withoutOwnPicture: number[] = [];
  backgrounds = true;
  /** Whether the template draws an icon beside each point. */
  drawsIcons = true;
  /** Whether it draws a handwritten label beside each point. */
  drawsLabels = false;
  /** Whether each point lies in a box of its own. */
  drawsBoxes = false;
  /** What the checks find besides a long title. */
  found: SlideIssue[] = [];
  /** The slide that says who made the carousel. */
  closing = 0;
  signature: SlideEditorState["signature"] = {
    name: "Ana Prado",
    handle: "anaprado",
    website: "",
    photo: false,
  };
  palette = ["#0a0e17", "#f59e0b"];
  /** The slides that show a picture. */
  picturePlaces: number[] = [];
  /** The slides on which the template draws an object. */
  drawings: number[] = [];
  /** The slides with a generated picture in the place of their drawing. */
  prints: number[] = [];
  /** The pictures asked for in the editor. */
  requested: PictureRequests = { requests: [], left: 20, style: "comic_neon" };
  /** The slides whose look hides a text. */
  unreadable: number[] = [];
  saves: SlideWork[][] = [];
  finished = 0;
  /** Answers given instead of the usual one, by request. */
  readonly instead: {
    open?: () => Response;
    save?: () => Response;
    draw?: () => Response;
    finish?: () => Response;
    versions?: () => Response;
    version?: () => Response;
    reword?: () => Response;
    pictures?: () => Response;
  } = {};
  /** What the writer was asked, and the words they answer with. */
  asked: RewordRequest[] = [];
  suggested = "Outras palavras";
  /** The whole text they answer with for the other language; null for none. */
  suggestedOther: string | null = null;

  approveAll(): void {
    this.slides = this.slides.map((one) => ({ ...one, approved: true }));
  }

  private filesOfStage(): SlideEditorState["files"] {
    if (this.stage !== "finished") {
      return null;
    }
    return this.filesPending ? "owed" : "ready";
  }

  state(): SlideEditorState {
    return {
      revision: this.revision,
      based_on: this.basedOn,
      saved_at: null,
      title: "Seguro **de vida**",
      stage: this.stage,
      languages: this.languages,
      running: this.running,
      pictures: this.stage === "finished" ? null : this.pictures,
      changed: this.changed,
      files_pending: this.filesPending,
      files: this.files ?? this.filesOfStage(),
      texts_final: this.textsFinal,
      on_instagram: this.onInstagram,
      fonts: FONTS,
      icons: ICONS,
      signature: this.signature,
      slides: this.slides.map((one) => ({
        ...one,
        slide_type: one.index === this.closing ? "cta" : "content",
        changed: this.ownChanged.includes(one.index),
        published: this.published[one.index] ?? {},
        limits: { pt: LIMITS, en: LIMITS },
      })),
      issues: [...tooLong(this.slides), ...this.found],
    };
  }

  /** Save as someone else would. */
  saveElsewhere(index: number, title: string): void {
    this.write([{ ...slide(index, title) }]);
  }

  private write(sent: SlideWork[]): void {
    this.slides = this.slides.map(
      (one) => sent.find((each) => each.index === one.index) ?? one,
    );
    this.revision += 1;
    this.changed = true;
  }

  private save(body: { revision: number; slides: SlideWork[] }): Response {
    if (body.revision !== this.revision) {
      return HttpResponse.json(
        { detail: "slide_draft_changed" },
        { status: CONFLICT },
      );
    }
    const issues = tooLong(body.slides.filter((one) => one.approved));
    if (issues.length > 0) {
      return HttpResponse.json(
        { detail: { code: "slides_held", slide_index: null, issues } },
        { status: HELD },
      );
    }
    this.saves.push(body.slides);
    this.write(body.slides);
    return HttpResponse.json(this.state());
  }

  /** Put the suggested words where the request says. */
  private reword(body: RewordRequest): Response {
    this.asked.push(body);
    const { start, end } = body.selection;
    const texts = this.slides.find((one) => one.index === body.slide_index)
      ?.texts[body.language];
    const text = Array.from(texts?.[body.path] ?? "");
    const [before, words, after] = [
      text.slice(0, start),
      text.slice(start, end),
      text.slice(end),
    ].map((part) => part.join(""));
    return HttpResponse.json({
      before: words,
      after: this.suggested,
      text: `${before ?? ""}${this.suggested}${after ?? ""}`,
      other: this.otherOf(body),
    });
  }

  /** The same text in the other language, with its change. */
  private otherOf({ language, path, slide_index }: RewordRequest): unknown {
    const text = this.suggestedOther;
    const other = language === "pt" ? "en" : "pt";
    const before = this.slides.find((one) => one.index === slide_index)?.texts[
      other
    ]?.[path];
    return text && { language: other, before, after: text, text };
  }

  private pictureOf(index: number): string {
    if (this.prints.includes(index)) {
      return '<div data-picture="shown"><div class="print-photo" data-art><img alt=""></div></div>';
    }
    if (this.drawings.includes(index)) {
      return "<svg><g data-art></g></svg>";
    }
    return this.picturePlaces.includes(index)
      ? '<div class="slide-artwork"><img alt=""></div>'
      : "";
  }

  private pointsOf({ lists, texts }: SlideWork, language: string): string {
    const icons = this.drawsIcons ? '<i class="summary-icon"></i>' : "";
    const label = '<i data-composition="tags"></i>';
    const icon = this.drawsLabels ? label : icons;
    return Object.entries(lists)
      .flatMap(([list, points]) =>
        points.map((_icon, at) => `${list}[${at}].title`),
      )
      .map(
        (path) =>
          `${icon}<slide-text data-edit="${path}">${texts[language]?.[path] ?? ""}</slide-text>`,
      )
      .map((point) =>
        this.drawsBoxes ? `<div class="summary-item">${point}</div>` : point,
      )
      .join("");
  }

  private fontLinks(): string {
    const used = JSON.stringify(this.slides.map(({ look }) => look));
    return FONTS.filter(({ name }) => used.includes(`"${name}"`))
      .map((font) => `<link rel="stylesheet" href="${font.address}">`)
      .join("");
  }

  private page(language: string): string {
    const drawn = this.slides.map((one) => {
      const { index, texts } = one;
      return (
        `<li><div class="slide" data-etiqueta-slide="${index}" id="s${index}"><h2><slide-text data-edit="heading">${texts[language]?.heading ?? ""}</slide-text></h2>` +
        `<p><slide-text data-edit="body">${texts[language]?.body ?? ""}</slide-text></p>${this.pointsOf(one, language)}${this.pictureOf(index)}</div></li>`
      );
    });
    return `<!doctype html><html><head><link rel="stylesheet" href="https://fonts.example/x">${this.fontLinks()}<style>h2{color:red}</style></head><body><ul>${drawn.join("")}</ul><footer>f</footer></body></html>`;
  }

  /** Answer the page's requests from this draft. */
  serve(): void {
    const { instead } = this;
    const at = (path: string): string => `*${path}`;
    server.use(
      http.get(at(API_ENDPOINTS.SLIDE_EDITOR(EDITED_PROJECT)), () =>
        instead.open ? instead.open() : HttpResponse.json(this.state()),
      ),
      http.put(
        at(API_ENDPOINTS.SLIDE_EDITOR(EDITED_PROJECT)),
        async ({ request }) => {
          const body = (await request.json()) as Parameters<
            SlideEditorApi["save"]
          >[0];
          return instead.save ? instead.save() : this.save(body);
        },
      ),
      http.get(
        at(API_ENDPOINTS.SLIDE_EDITOR_DRAWING(EDITED_PROJECT, ":language")),
        ({ params }) =>
          instead.draw
            ? instead.draw()
            : HttpResponse.json({
                revision: this.revision,
                page: this.page(String(params.language)),
                slide_selector: ".slide",
                page_width: 1400,
                page_height: 1800,
                without_picture: this.withoutPicture,
                without_own_picture: this.withoutOwnPicture,
                backgrounds: this.backgrounds,
                palette: this.palette,
              }),
      ),
      http.get(
        at(
          API_ENDPOINTS.SLIDE_EDITOR_READABILITY(EDITED_PROJECT, {
            slide: ":slide",
            language: ":language",
          }),
        ),
        ({ params }) =>
          HttpResponse.json(
            this.unreadable
              .filter((slide) => String(slide) === params.slide)
              .map((slide) => ({
                code: "text_unreadable",
                message: "",
                slide_index: slide,
                locale: params.language,
                field: null,
                blocking: true,
              })),
          ),
      ),
      http.get(at(API_ENDPOINTS.SLIDE_EDITOR_VERSIONS(EDITED_PROJECT)), () =>
        instead.versions
          ? instead.versions()
          : HttpResponse.json(this.versions),
      ),
      http.get(
        at(`${API_ENDPOINTS.SLIDE_EDITOR_VERSIONS(EDITED_PROJECT)}/:number`),
        ({ params }) =>
          instead.version
            ? instead.version()
            : HttpResponse.json(
                this.versions.find(
                  (one) => String(one.number) === params.number,
                ),
              ),
      ),
      http.get(at(API_ENDPOINTS.STUDIO_TEAM), () =>
        HttpResponse.json([WRITER]),
      ),
      http.post(
        at(API_ENDPOINTS.SLIDE_EDITOR_REWORD(EDITED_PROJECT)),
        async ({ request }) => {
          const body = (await request.json()) as RewordRequest;
          return instead.reword ? instead.reword() : this.reword(body);
        },
      ),
      http.get(
        at(API_ENDPOINTS.SLIDE_EDITOR_PICTURE_REQUESTS(EDITED_PROJECT)),
        () => HttpResponse.json(this.requested),
      ),
      http.post(at(API_ENDPOINTS.SLIDE_EDITOR_PICTURES(EDITED_PROJECT)), () => {
        if (instead.pictures) {
          return instead.pictures();
        }
        this.picturesAsked += 1;
        this.pictures = {
          state: "starting",
          reason: null,
          detail: "",
          low_voice: [],
        };
        return HttpResponse.json({ outcome: "started" });
      }),
      http.post(at(API_ENDPOINTS.SLIDE_EDITOR_FINISH(EDITED_PROJECT)), () => {
        if (instead.finish) {
          return instead.finish();
        }
        this.finished += 1;
        this.changed = false;
        return HttpResponse.json({
          outcome:
            this.stage === "finished" ? "files_made" : "review_continues",
        });
      }),
    );
  }
}
