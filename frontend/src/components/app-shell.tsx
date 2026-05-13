import { EditorStageShell } from "@/features/editor/editor-stage-shell";
import { PreviewPanel } from "@/features/preview/preview-panel";
import { UploadPanel } from "@/features/upload/upload-panel";

export function AppShell() {
  return (
    <main className="mx-auto flex min-h-screen max-w-7xl flex-col gap-6 px-6 py-8">
      <header className="space-y-2 border-b border-line pb-6">
        <p className="text-sm uppercase tracking-[0.3em] text-accent">
          Projecraft V1
        </p>
        <h1 className="text-3xl font-semibold">Planar compositing workspace</h1>
        <p className="max-w-3xl text-sm text-muted">
          The frontend is intentionally thin. It collects inputs, supports
          manual placement, and reflects backend output. Rendering quality lives
          in the FastAPI pipeline.
        </p>
      </header>

      <section className="grid gap-6 lg:grid-cols-[320px_minmax(0,1fr)_320px]">
        <UploadPanel />
        <EditorStageShell />
        <PreviewPanel />
      </section>
    </main>
  );
}
