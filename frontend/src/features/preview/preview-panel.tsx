import { API_BASE_URL } from "@/lib/api/client";

export function PreviewPanel() {
  return (
    <aside className="space-y-4 rounded-2xl border border-line bg-panel p-4">
      <div>
        <h2 className="text-lg font-medium">Preview</h2>
        <p className="text-sm text-muted">
          Preview panes will display backend PNG output and optional
          intermediates.
        </p>
      </div>

      <div className="flex min-h-72 items-center justify-center rounded-xl border border-dashed border-line bg-panelAlt p-6 text-center text-sm text-muted">
        No render yet. This panel should only show API results, never simulated
        frontend compositing.
      </div>

      <div className="rounded-xl border border-line bg-panelAlt p-3 text-sm text-muted">
        Backend target: <span className="text-white">{API_BASE_URL}</span>
      </div>
    </aside>
  );
}
