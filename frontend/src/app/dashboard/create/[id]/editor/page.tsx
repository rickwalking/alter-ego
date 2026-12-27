import { drawingFont } from "@/app/dashboard/create/[id]/drawing-font";
import { SlideEditorPage } from "@/modules/slide-editor";

export default async function EditSlidesPage({
  params,
}: Readonly<{ params: Promise<{ id: string }> }>): Promise<React.ReactElement> {
  const { id } = await params;
  return (
    <SlideEditorPage projectId={id} fontClassName={drawingFont.className} />
  );
}
