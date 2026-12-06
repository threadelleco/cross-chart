/** Brand mark: a small 3 x 3 block of cross stitches. */
export function StitchMark({ className = "h-8 w-8" }: { className?: string }) {
  const cells = [
    [0, 1, 0],
    [1, 1, 1],
    [0, 1, 0],
  ];
  return (
    <svg viewBox="0 0 30 30" className={className} aria-hidden="true">
      <rect x="0.5" y="0.5" width="29" height="29" rx="4" className="fill-paper stroke-rule" />
      {cells.flatMap((row, r) =>
        row.map((on, c) => {
          const x = 3 + c * 8;
          const y = 3 + r * 8;
          return (
            <g key={`${r}-${c}`} className={on ? "stroke-floss" : "stroke-ink-faint/40"} strokeWidth="1.8" strokeLinecap="round">
              <line x1={x + 1} y1={y + 1} x2={x + 7} y2={y + 7} />
              <line x1={x + 7} y1={y + 1} x2={x + 1} y2={y + 7} />
            </g>
          );
        }),
      )}
    </svg>
  );
}
