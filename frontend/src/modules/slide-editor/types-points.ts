import type { SlideIcon } from "@/schemas/slide-editor";
import type { EditorPartProps, SidePanelProps, TextRowProps } from "./types";

/** One text, and every text the slide shows. */
export interface DrawnText {
  path: string;
  drawn: Set<string>;
}

export interface PointListProps extends SidePanelProps {
  list: string;
  /** The rows of texts, drawn by the list of all texts. */
  row: (path: string, name: string) => React.ReactElement<TextRowProps>;
}

export interface AddedTextsProps extends EditorPartProps {
  /** The rows of texts, drawn by the list of all texts. */
  row: PointListProps["row"];
}

export interface AddButtonProps {
  disabled: boolean;
  onAdd: () => void;
  children: React.ReactNode;
}

export interface PointLabelProps extends EditorPartProps {
  path: string;
}

export interface PointToolsProps extends EditorPartProps {
  list: string;
  at: number;
  /** Whether the slide shows an icon beside its points. */
  hasIcons: boolean;
}

export interface PointOrderProps {
  number: number;
  count: number;
  fixed: boolean;
  onMove: (step: number) => void;
}

export interface IconPickerProps {
  id: string;
  icons: SlideIcon[];
  chosen: string;
  /** Whether a point may also have none. */
  canBeNone?: boolean;
  onChoose: (icon: string) => void;
}

export interface IconImageProps {
  drawing: string;
}
