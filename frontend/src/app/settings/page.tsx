import { SystemPanel } from "@/components/SystemPanel";

export default function SettingsPage() {
  return (
    <div className="mx-auto max-w-3xl px-10 py-12">
      <p className="text-xs uppercase tracking-[0.2em] text-ink-faint">Configuration</p>
      <h1 className="mt-2 font-display text-5xl tracking-tight">Settings</h1>
      <p className="mt-3 text-ink-soft">
        AI providers are configured on the backend through the <code className="font-mono text-sm">.env</code> file,
        so API keys never reach this browser. This page shows only whether each provider is set up.
      </p>
      <div className="mt-10">
        <SystemPanel />
      </div>
      <div className="mt-6 rounded-xl border border-rule bg-paper p-6 text-sm text-ink-soft">
        <h2 className="font-display text-lg text-ink">How to configure</h2>
        <ol className="mt-3 list-decimal space-y-1 pl-5">
          <li>Copy <code className="font-mono">.env.example</code> to <code className="font-mono">.env</code> in the project folder.</li>
          <li>Set <code className="font-mono">THREADELLE_IMAGE_PROVIDER</code> and <code className="font-mono">THREADELLE_IMAGE_API_KEY</code> (and the TEXT pair).</li>
          <li>Restart the backend.</li>
        </ol>
        <p className="mt-3 text-xs text-ink-faint">No provider adapter exists yet (Phase 2). Live AI integration has not been verified.</p>
      </div>
    </div>
  );
}
