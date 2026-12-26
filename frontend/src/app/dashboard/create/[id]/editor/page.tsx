import { JetBrains_Mono } from "next/font/google";
import { SlideEditorPage } from "@/modules/slide-editor";

/** A family the slides of the personal studio are drawn with. */
const drawingFont = JetBrains_Mono({
  subsets: ["latin"],
  display: "swap",
});

export default async function EditSlidesPage({
  params,
}: Readonly<{ params: Promise<{ id: string }> }>): Promise<React.ReactElement> {
  const { id } = await params;
  return (
    <SlideEditorPage projectId={id} fontClassName={drawingFont.className} />
  );
}
