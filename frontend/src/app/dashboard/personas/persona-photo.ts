const SIDE = 640;
const QUALITY = 0.88;
const JPEG = "image/jpeg";
const PAPER = "#ffffff";

/** The middle of the photo as a small square JPEG, in an address that holds it. */
export async function squarePhoto(file: File): Promise<string> {
  const photo = await createImageBitmap(file);
  const side = Math.min(photo.width, photo.height);
  const canvas = document.createElement("canvas");
  canvas.width = SIDE;
  canvas.height = SIDE;
  const paper = canvas.getContext("2d");
  if (!paper) {
    throw new Error("no canvas");
  }
  paper.fillStyle = PAPER;
  paper.fillRect(0, 0, SIDE, SIDE);
  const [left, top] = [(photo.width - side) / 2, (photo.height - side) / 2];
  paper.drawImage(photo, left, top, side, side, 0, 0, SIDE, SIDE);
  photo.close();
  return canvas.toDataURL(JPEG, QUALITY);
}
