"use client";

import dynamic from "next/dynamic";

const EditorStage = dynamic(
  () => import("./editor-stage").then((module) => module.EditorStage),
  {
    ssr: false,
    loading: () => (
      <section className="rounded-2xl border border-line bg-panel p-4">
        <div className="flex min-h-[560px] items-center justify-center rounded-xl border border-line bg-canvas text-sm text-muted">
          Loading editor surface...
        </div>
      </section>
    ),
  },
);

export function EditorStageShell() {
  return <EditorStage />;
}
