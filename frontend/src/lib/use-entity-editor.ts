"use client";

import { useState } from "react";

/** A named record a dashboard page lists, edits and deletes. */
export interface EditableEntity {
  id: string;
  name: string;
}

/** The writes of a REST collection the editor drives. */
export interface EntityEditorWrites<P> {
  create: (data: P) => Promise<unknown>;
  update: (id: string, data: P) => Promise<unknown>;
  delete: (id: string) => Promise<boolean>;
}

type EditorView<T> =
  | { kind: "list" }
  | { kind: "create"; copied?: T }
  | { kind: "edit"; item: T };

const LIST_VIEW = { kind: "list" } as const;

export interface EntityDeleteActions<T> {
  /** The item awaiting confirmation; null while nothing is being deleted. */
  item: T | null;
  onConfirm: (item: T) => Promise<void>;
  onClose: () => void;
}

export interface EntityEditor<T extends EditableEntity, P> {
  showingList: boolean;
  /** The item open in the form; undefined while creating. */
  editing: T | undefined;
  /** The item a new one starts from; undefined for an empty form. */
  copied: T | undefined;
  /** Remounts the form whenever a different item (or a new one) opens. */
  formKey: string;
  listActions: {
    onCreate: () => void;
    onEdit: (item: T) => void;
    onCopy: (item: T) => void;
    onDelete: (item: T) => void;
  };
  formActions: {
    onSave: (payload: P) => Promise<void>;
    onCancel: () => void;
  };
  deleteActions: EntityDeleteActions<T>;
}

/** The delete confirmation: open on an item, closed once the delete succeeds. */
function useDeleteConfirmation<T extends EditableEntity>(
  remove: (id: string) => Promise<boolean>,
): EntityDeleteActions<T> & { open: (item: T) => void } {
  const [item, setItem] = useState<T | null>(null);
  return {
    item,
    open: setItem,
    onConfirm: async (target) => {
      await remove(target.id);
      setItem(null);
    },
    onClose: () => setItem(null),
  };
}

/** The item open in the form, or the one a new item starts from. */
function openItems<T>(view: EditorView<T>): {
  editing: T | undefined;
  copied: T | undefined;
} {
  return {
    editing: view.kind === "edit" ? view.item : undefined,
    copied: view.kind === "create" ? view.copied : undefined,
  };
}

function listActionsOf<T extends EditableEntity>(
  setView: (view: EditorView<T>) => void,
  onDelete: (item: T) => void,
): EntityEditor<T, never>["listActions"] {
  return {
    onCreate: () => setView({ kind: "create" }),
    onEdit: (item) => setView({ kind: "edit", item }),
    onCopy: (copied) => setView({ kind: "create", copied }),
    onDelete,
  };
}

/**
 * The list ⇄ create/edit form switch and the delete confirmation of a
 * dashboard collection page: a save returns to the list, a delete closes
 * the confirmation.
 */
export function useEntityEditor<T extends EditableEntity, P>(
  writes: EntityEditorWrites<P>,
): EntityEditor<T, P> {
  const [view, setView] = useState<EditorView<T>>(LIST_VIEW);
  const { open, ...deleteActions } = useDeleteConfirmation<T>(writes.delete);
  const { editing, copied } = openItems(view);
  const showList = (): void => setView(LIST_VIEW);

  const save = async (payload: P): Promise<void> => {
    if (editing) {
      await writes.update(editing.id, payload);
    } else {
      await writes.create(payload);
    }
    showList();
  };

  return {
    showingList: view.kind === "list",
    editing,
    copied,
    formKey: editing?.id ?? view.kind,
    listActions: listActionsOf(setView, open),
    formActions: { onSave: save, onCancel: showList },
    deleteActions,
  };
}
