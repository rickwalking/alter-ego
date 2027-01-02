"use client";

import { useCallback, useState } from "react";
import type { FilePick } from "./types";

const FILE_EXTENSION = /\.[^/.]+$/;

/** Drag/drop + file picker state; the title defaults to the file name. */
export function useFilePick(
  title: string,
  setTitle: (value: string) => void,
): FilePick {
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const pick = useCallback(
    (file: File | undefined) => {
      if (!file) return;
      setSelectedFile(file);
      if (!title) setTitle(file.name.replace(FILE_EXTENSION, ""));
    },
    [title, setTitle],
  );
  const dropZone = {
    onDragOver: (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(true);
    },
    onDragLeave: (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
    },
    onDrop: (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      pick(e.dataTransfer.files[0]);
    },
  };
  const onFileInput = (e: React.ChangeEvent<HTMLInputElement>) =>
    pick(e.target.files?.[0]);
  return { isDragging, selectedFile, setSelectedFile, dropZone, onFileInput };
}
