export function UploadPanel() {
  return (
    <aside className="space-y-4 rounded-2xl border border-line bg-panel p-4">
      <div>
        <h2 className="text-lg font-medium">Inputs</h2>
        <p className="text-sm text-muted">
          Upload controls will map directly to the backend contract.
        </p>
      </div>

      <div className="space-y-3">
        <label className="block rounded-xl border border-dashed border-line bg-panelAlt p-4 text-sm text-muted">
          Surface image
          <input className="mt-2 block w-full text-sm" type="file" disabled />
        </label>

        <label className="block rounded-xl border border-dashed border-line bg-panelAlt p-4 text-sm text-muted">
          Artwork image
          <input className="mt-2 block w-full text-sm" type="file" disabled />
        </label>
      </div>

      <dl className="space-y-3 text-sm text-muted">
        <div className="rounded-xl border border-line bg-panelAlt p-3">
          <dt className="font-medium text-white">Blend modes</dt>
          <dd>Multiply, overlay, soft light, screen, linear burn.</dd>
        </div>
        <div className="rounded-xl border border-line bg-panelAlt p-3">
          <dt className="font-medium text-white">Render controls</dt>
          <dd>
            Opacity, brightness, contrast, shadow strength, texture strength,
            feather radius.
          </dd>
        </div>
      </dl>
    </aside>
  );
}
