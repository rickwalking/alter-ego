/** The design families a carousel can be created with, in any studio. */
export const DESIGN_FAMILY_VALUES = [
  "cartaz_de_feira",
  "parede_de_numeros",
  "legenda_de_filme",
  "o_vale_acende",
  "a_rua_abre",
  "eco",
] as const;

export type DesignFamily = (typeof DESIGN_FAMILY_VALUES)[number];

/** The studio's own design: the request names no family. */
export const STUDIO_DESIGN = "";

export type SlideDesign = DesignFamily | typeof STUDIO_DESIGN;

export interface SlideDesignOption {
  value: SlideDesign;
  /** Under `create.design.options`. */
  labelKey: string;
  /** Three slides side by side, 720 x 300. */
  preview: string;
}

/** The size of every preview file. */
export const SLIDE_DESIGN_PREVIEW = { WIDTH: 720, HEIGHT: 300 } as const;

/** One line per design: the studio's own first, then the families. */
export const SLIDE_DESIGNS: readonly SlideDesignOption[] = [
  {
    value: STUDIO_DESIGN,
    labelKey: "studio",
    preview: "/slide-designs/studio.webp",
  },
  {
    value: "o_vale_acende",
    labelKey: "o_vale_acende",
    preview: "/slide-designs/o-vale-acende.webp",
  },
  {
    value: "a_rua_abre",
    labelKey: "a_rua_abre",
    preview: "/slide-designs/a-rua-abre.webp",
  },
  {
    value: "eco",
    labelKey: "eco",
    preview: "/slide-designs/eco.webp",
  },
  {
    value: "cartaz_de_feira",
    labelKey: "cartaz_de_feira",
    preview: "/slide-designs/cartaz-de-feira.webp",
  },
  {
    value: "parede_de_numeros",
    labelKey: "parede_de_numeros",
    preview: "/slide-designs/parede-de-numeros.webp",
  },
  {
    value: "legenda_de_filme",
    labelKey: "legenda_de_filme",
    preview: "/slide-designs/legenda-de-filme.webp",
  },
];
