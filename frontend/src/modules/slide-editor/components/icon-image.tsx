import type { IconImageProps } from "../types-points";

const SVG = "http://www.w3.org/2000/svg";

/** An icon the slides can have, in the colour of the text around it. */
export function IconImage({
  drawing,
}: Readonly<IconImageProps>): React.ReactElement {
  const file = drawing.replace("<svg ", `<svg xmlns="${SVG}" `);
  const mask = `url("data:image/svg+xml,${encodeURIComponent(file)}") center / contain no-repeat`;
  return (
    <span
      aria-hidden="true"
      className="block size-5 bg-current"
      style={{ mask }}
    />
  );
}
