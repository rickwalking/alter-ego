import type {
  Backdrop,
  Shade,
  SlideLook,
  TextStyle,
  WordStyle,
} from "@/schemas/slide-look";
import type { FILTERS, ITEM_COLORS, SHADES } from "./look-constants";
import type { EditorPartProps, EditorView, TextPart } from "./types";

export type FilterName = keyof typeof FILTERS;
export type ItemColor = (typeof ITEM_COLORS)[number];
export type ShadeName = keyof typeof SHADES;

/** Styled words of a text: which ones, and what they change. */
export type StyledWords = Pick<WordStyle, "words" | "nth">;

/** What the person can change about words, and what about a whole text as well. */
export type WordChange = Partial<Pick<WordStyle, "bold" | "italic" | "color">>;
export type TextChange = Partial<TextStyle>;

/** Slant or colour, which words and whole texts change the same way. */
export type LetterChange = (
  change: Pick<WordChange, "italic" | "color">,
  control?: string,
) => void;

export interface ItalicToggleProps {
  italic: boolean | null | undefined;
  onChange: LetterChange;
}

export interface LetterColorProps {
  color: string | null;
  /** What is coloured, so that one move of the colour is one step. */
  control: string;
  onChange: LetterChange;
}

export interface ChoiceOption<Value extends string> {
  value: Value;
  label: string;
}

export interface ChoiceProps<Value extends string> {
  label: string;
  /** Keep the name for screen readers when a heading already shows it. */
  hideLabel?: boolean;
  value: Value | null;
  options: ChoiceOption<Value>[];
  onChoose: (value: Value) => void;
}

export interface StyleSelectProps {
  label: string;
  /** Empty is the template's own. */
  value: string;
  options: ChoiceOption<string>[];
  onChoose: (value: string) => void;
}

export interface LookSliderProps {
  label: string;
  value: number;
  range: { min: number; max: number; unit: string };
  onChange: (value: number) => void;
}

export interface ColorFieldProps {
  label: string;
  value: string | null;
  onChange: (color: string) => void;
  /** Go back to the template's colour; without it there is always one chosen. */
  onClear?: () => void;
}

export interface LookSectionProps {
  title: string;
  children: React.ReactNode;
}

export interface LookPartProps {
  look: SlideLook;
  /** Change one part of the look. */
  onChange: (change: Partial<SlideLook>, control?: string) => void;
}

export interface BackdropControlsProps extends LookPartProps {
  view: EditorView;
}

export interface PartColorsProps extends LookPartProps {
  /** Without one the slide has a ground to colour. */
  hasPicture: boolean;
}

export interface ItemColorsProps extends EditorPartProps {
  /** The item, as the look names it. */
  item: string;
  /** What of it is drawn in a colour. */
  offered: ItemColor[];
}

export interface LabelControlsProps extends LookPartProps {
  language: string;
}

export interface PictureControlsProps {
  backdrop: Backdrop;
  onChange: (change: Partial<Backdrop>, control?: string) => void;
}

export interface ShadeFieldsProps {
  shade: Shade;
  onChange: (change: Partial<Shade>, control?: string) => void;
}

export interface WordControlsProps extends EditorPartProps {
  part: TextPart;
}

export interface ToggleProps {
  label: string;
  className: string;
  pressed: boolean;
  onToggle: (pressed: boolean) => void;
}
