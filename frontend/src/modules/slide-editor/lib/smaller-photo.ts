import {
  PHOTO_ENOUGH,
  PHOTO_QUALITY,
  PHOTO_SENT_AS_IT_IS,
} from "../look-constants";

const JPEG = "image/jpeg";
/** Keeps a transparent background, which a JPEG would paint over. */
const WEBP = "image/webp";

function written(
  canvas: HTMLCanvasElement,
  type: string,
): Promise<Blob | null> {
  return new Promise((resolve) => {
    canvas.toBlob(resolve, type, PHOTO_QUALITY);
  });
}

async function drawnSmaller(file: File): Promise<File> {
  const photo = await createImageBitmap(file);
  const covers = Math.max(
    PHOTO_ENOUGH.width / photo.width,
    PHOTO_ENOUGH.height / photo.height,
  );
  if (covers >= 1 && file.size <= PHOTO_SENT_AS_IT_IS) {
    return file;
  }
  const scale = Math.min(covers, 1);
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(photo.width * scale);
  canvas.height = Math.round(photo.height * scale);
  canvas.getContext("2d")?.drawImage(photo, 0, 0, canvas.width, canvas.height);
  photo.close();
  const blob = await written(canvas, file.type === JPEG ? JPEG : WEBP);
  return blob === null
    ? file
    : new File([blob], file.name, { type: blob.type });
}

/** The photo no larger than a slide needs; as it is when the browser cannot read it. */
export async function smallerPhoto(file: File): Promise<File> {
  try {
    return await drawnSmaller(file);
  } catch {
    return file;
  }
}
