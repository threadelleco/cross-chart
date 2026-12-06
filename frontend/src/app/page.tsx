import Link from "next/link";
import { SystemPanel } from "@/components/SystemPanel";

const FEATURES = [
  {
    title: "Image to chart",
    text: "Upload a picture, choose the stitch width and number of colours, and get a counted grid chart.",
  },
  {
    title: "Real DMC threads",
    text: "Every colour is matched to a DMC floss, with symbols, stitch counts and skein estimates.",
  },
  {
    title: "Three PDF editions",
    text: "Colour, black and white symbols, and a Pattern Keeper friendly PDF, ready to print or sell.",
  },
];

export default function Home() {
  return (
    <div className="mx-auto max-w-6xl px-10 py-12">
      <header className="border-b border-rule pb-10">
        <p className="text-xs uppercase tracking-[0.2em] text-floss">Threadelle Cross Stitch</p>
        <h1 className="mt-3 max-w-2xl font-display text-5xl leading-tight tracking-tight">
          Turn any picture into a cross stitch pattern.
        </h1>
        <p className="mt-4 max-w-xl text-ink-soft">
          Make professional counted cross stitch charts with DMC thread lists and printable PDFs.
        </p>
        <Link
          href="/cross-stitch"
          className="mt-7 inline-block rounded-md bg-floss px-6 py-3 text-sm font-medium text-paper shadow-sm transition hover:bg-ink"
        >
          Make a new chart
        </Link>
      </header>

      <section className="mt-10 grid gap-8 lg:grid-cols-[1fr_320px]">
        <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-1 xl:grid-cols-3">
          {FEATURES.map((f) => (
            <div key={f.title} className="rounded-xl border border-rule bg-paper p-6">
              <span className="font-mono text-lg text-floss" aria-hidden="true">
                ✕
              </span>
              <h2 className="mt-2 font-display text-lg">{f.title}</h2>
              <p className="mt-2 text-sm text-ink-soft">{f.text}</p>
            </div>
          ))}
        </div>

        <SystemPanel />
      </section>
    </div>
  );
}
