import type { SlideIcon } from "@/schemas/slide-editor";
import type { EditorPartProps, SidePanelProps, TextRowProps } from "./types";

/** A point of a list: where it was, or null for a new one, and its icon. */
export interface Point {
  from: number | null;
  icon: string;
}

/** One text, and every text the slide shows. */
export interface DrawnText {
  path: string;
  drawn: Set<string>;
}

/** Other points for one list of a slide. */
export interface Rearranged {
  slide: number;
  list: string;
  points: Point[];
}

export interface PointListProps extends SidePanelProps {
  list: string;
  /** The rows of texts, drawn by the list of all texts. */
  row: (path: string, name: string) => React.ReactElement<TextRowProps>;
}

export interface PointRowProps extends PointListProps {
  at: number;
}

export interface PointToolsProps extends EditorPartProps {
  list: string;
  at: number;
  /** Whether the slide shows an icon beside its points. */
  hasIcons: boolean;
}

export interface IconPickerProps {
  id: string;
  icons: SlideIcon[];
  chosen: string;
  onChoose: (icon: string) => void;
}

export interface IconImageProps {
  drawing: string;
}
