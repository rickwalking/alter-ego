/**
 * What a text field of a form holds right now.
 *
 * A browser can fill a field before React runs. No change event reaches React then, so
 * the form itself is asked, and not a state that was kept beside it.
 */
export function formText(form: HTMLFormElement, name: string): string {
  const value = new FormData(form).get(name);
  return typeof value === "string" ? value : "";
}
