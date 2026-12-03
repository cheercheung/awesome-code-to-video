import React from 'react';
import {rng} from './rand';

// Painterly building blocks. Keep the className "brushstroke": the wireframe pass in Compare.tsx dims it.

export type Stroke = {x: number; y: number; w: number; h: number; c: string; o: number; r: number};

// Scatter n tapered strokes. pick() returns a position or null to reject it.
export const strokes = (
  seed: number,
  n: number,
  pick: (r: () => number) => {x: number; y: number} | null,
  colors: string[],
  w: [number, number],
  h: [number, number],
  o: [number, number] = [0.5, 1],
  rot = 2,
): Stroke[] => {
  const r = rng(seed);
  const out: Stroke[] = [];
  let guard = 0;
  while (out.length < n && guard++ < n * 30) {
    const p = pick(r);
    if (!p) continue;
    out.push({
      ...p,
      w: w[0] + r() * (w[1] - w[0]),
      h: h[0] + r() * (h[1] - h[0]),
      c: colors[Math.floor(r() * colors.length)],
      o: o[0] + r() * (o[1] - o[0]),
      r: (r() - 0.5) * rot,
    });
  }
  return out;
};

const strokePath = (k: Stroke) => {
  const x0 = k.x - k.w / 2;
  const x1 = k.x + k.w / 2;
  const h = k.h / 2;
  return `M ${x0} ${k.y} Q ${k.x - k.w * 0.25} ${k.y - h * 1.3} ${k.x} ${k.y - h} Q ${k.x + k.w * 0.3} ${k.y - h * 0.8} ${x1} ${k.y} Q ${k.x + k.w * 0.25} ${k.y + h * 1.1} ${k.x} ${k.y + h} Q ${k.x - k.w * 0.3} ${k.y + h * 0.9} ${x0} ${k.y} Z`;
};

export const Strokes: React.FC<{s: Stroke[]}> = ({s}) => (
  <g className="brushstroke">
    {s.map((k, i) => (
      <path key={i} d={strokePath(k)} fill={k.c} opacity={k.o} transform={`rotate(${k.r} ${k.x} ${k.y})`} />
    ))}
  </g>
);

// Filters: rough painted edges, horizontal brush streaks, and the source's resolution limit.
export const BrushDefs: React.FC<{blur: number}> = ({blur}) => (
  <defs>
    <filter id="rough" x="-10%" y="-40%" width="120%" height="180%">
      <feTurbulence type="fractalNoise" baseFrequency="0.014 0.05" numOctaves="3" seed="3" />
      <feDisplacementMap in="SourceGraphic" scale="16" xChannelSelector="R" yChannelSelector="G" />
      <feGaussianBlur stdDeviation="1.6" />
    </filter>
    <filter id="brush" x="-5%" y="-60%" width="110%" height="220%">
      <feTurbulence type="fractalNoise" baseFrequency="0.035 0.22" numOctaves="2" seed="11" />
      <feDisplacementMap in="SourceGraphic" scale="5" xChannelSelector="R" yChannelSelector="G" />
      <feGaussianBlur stdDeviation="0.9" />
    </filter>
    <filter id="ink" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.07" numOctaves="2" seed="31" />
      <feDisplacementMap in="SourceGraphic" scale="2.2" xChannelSelector="R" yChannelSelector="G" />
      <feGaussianBlur stdDeviation="0.55" />
    </filter>
    {/* lives in world space, so it grows as the camera pushes in, like a resolution-limited source */}
    <filter id="worldSoft" x="-5%" y="-5%" width="110%" height="110%">
      <feGaussianBlur stdDeviation={blur} />
    </filter>
  </defs>
);
