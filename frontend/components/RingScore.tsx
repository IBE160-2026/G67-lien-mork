import type { Fordeling } from "@/lib/api";
import { ringSegmenter } from "@/lib/ring";

const STORRELSE = 180;
const TYKKELSE = 23;
const RADIUS = (STORRELSE - TYKKELSE) / 2;
const OMKRETS = 2 * Math.PI * RADIUS;
const MIDT = STORRELSE / 2;

/**
 * Scoren som ring (DESIGN.md, ring-score): 180 px, 23 px tykk. Treff-segmentet, så
 * Delvis treff-segmentet, resten er sporet. Mellom segmentene ligger en 2 px strek i
 * surface. Lengdene kommer fra `ringSegmenter` (ringen fylt til `score`, Delvis treff
 * er resten etter Treff); tallet midt i er `score`.
 */
export function RingScore({ score, fordeling }: { score: number; fordeling: Fordeling }) {
  const segmenter = ringSegmenter(score, fordeling);
  const treff = segmenter.treff * OMKRETS;
  const delvis = segmenter.delvis * OMKRETS;
  // Vinkel (grader fra toppen, med klokka) der Treff slutter og Delvis treff begynner.
  const skille = segmenter.treff * 360;

  return (
    <div
      role="img"
      aria-label={`Score ${score} av 100`}
      className="relative grid size-[180px] shrink-0 place-items-center"
    >
      <svg
        aria-hidden="true"
        width={STORRELSE}
        height={STORRELSE}
        viewBox={`0 0 ${STORRELSE} ${STORRELSE}`}
        className="absolute inset-0"
      >
        <g transform={`rotate(-90 ${MIDT} ${MIDT})`} fill="none" strokeWidth={TYKKELSE}>
          <circle cx={MIDT} cy={MIDT} r={RADIUS} className="stroke-line" />
          {treff > 0 && (
            <circle
              cx={MIDT}
              cy={MIDT}
              r={RADIUS}
              className="stroke-hit"
              strokeDasharray={`${treff} ${OMKRETS}`}
            />
          )}
          {delvis > 0 && (
            <circle
              cx={MIDT}
              cy={MIDT}
              r={RADIUS}
              className="stroke-partial"
              strokeDasharray={`${delvis} ${OMKRETS}`}
              strokeDashoffset={-treff}
            />
          )}
        </g>
        {treff > 0 && delvis > 0 && (
          <line
            x1={MIDT}
            y1={0}
            x2={MIDT}
            y2={TYKKELSE + 1}
            strokeWidth={2}
            className="stroke-surface"
            transform={`rotate(${skille} ${MIDT} ${MIDT})`}
          />
        )}
      </svg>
      <div aria-hidden="true" className="relative grid place-items-center text-center">
        <span className="text-ring-number text-ink">{score}</span>
        <span className="text-note text-ink-muted">av 100</span>
      </div>
    </div>
  );
}
