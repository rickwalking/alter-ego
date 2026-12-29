import type { SlideSignature } from "@/schemas/slide-look";
import type { EditorPartProps } from "./types";

/** The parts of a signature a person types. */
export type WrittenPart = "name" | "handle" | "website";

export interface SignatureFieldProps {
  part: WrittenPart;
  /** What a person wrote; null while the author's own is shown. */
  written: string | null;
  own: string;
  onChange: (part: WrittenPart, value: string | null) => void;
}

export interface SignaturePhotoProps extends EditorPartProps {
  photo: SlideSignature["photo"];
  onChange: (photo: string | null) => void;
}
