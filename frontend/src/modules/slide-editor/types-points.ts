import type { SlideIcon } from "@/schemas/slide-editor";
import type { ItemColor } from "./types-look";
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

/** What of a point's look can be opened, as keys of its translations. */
export type PointLook = "icon" | "color";

/** One point: its place, and what each of its tools is called. */
export interface PointPlace {
  list: string;
  at: number;
  name: (tool: PointLook) => string;
}

interface OpenLook extends EditorPartProps {
  point: PointPlace;
  /** The id of what is opened. */
  panel: string;
}

export interface PointLooksProps extends OpenLook {
  offered: PointLook[];
  open: PointLook | null;
  onOpen: (tool: PointLook | null) => void;
}

export interface PointPanelProps extends OpenLook {
  /** The point, as the look names it. */
  item: string;
  colors: ItemColor[];
  open: PointLook;
  onClose: () => void;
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
