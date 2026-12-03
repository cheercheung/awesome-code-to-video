import React, {useMemo} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import cfg from './remake.config.json';
import cams from './camera.json';
import {BrushDefs, Strokes, strokes} from './brush';

// Replace the example layers below with your shot. Coordinates are WORLD coordinates:
// the reference's last frame (see gen/track.py). Read them off a gridded zoom of that frame.
const W = cfg.width;
const H = cfg.height;
const HORIZON = H * 0.45;

const Background: React.FC = () => {
  const skyStrokes = useMemo(
    () => strokes(21, 80, (r) => ({x: -40 + r() * (W + 80), y: r() * HORIZON}), ['#d36ab2', '#c3206f', '#d684b0'], [80, 260], [6, 16], [0.4, 0.8]),
    [],
  );
  const seaStrokes = useMemo(
    () => strokes(66, 200, (r) => ({x: -40 + r() * (W + 80), y: HORIZON + r() * (H - HORIZON)}), ['#d08a98', '#b04868', '#c66c80'], [60, 300], [2, 6], [0.35, 0.8], 0.6),
    [],
  );
  return (
    <g>
      {/* sky: flat base + brush strokes + a painted mass with rough edges */}
      <rect x={-80} y={-80} width={W + 160} height={HORIZON + 80} fill="#c3206f" />
      <g filter="url(#rough)">
        <Strokes s={skyStrokes} />
      </g>
      <g filter="url(#rough)">
        <path d={`M ${W * 0.55} ${H * 0.1} Q ${W * 0.7} ${H * 0.04} ${W + 40} ${H * 0.06} L ${W + 40} ${H * 0.17} Q ${W * 0.75} ${H * 0.19} ${W * 0.58} ${H * 0.15} Z`} fill="#b8186a" />
      </g>
      <circle cx={W * 0.47} cy={HORIZON + 20} r={H * 0.2} fill="#d6d0aa" filter="url(#rough)" />
      {/* sea */}
      <rect x={-80} y={HORIZON} width={W + 160} height={H - HORIZON + 80} fill="#b85c72" />
      <g filter="url(#brush)">
        <Strokes s={seaStrokes} />
      </g>
    </g>
  );
};

// Characters and objects: hand-written paths with dark ink lines.
const Figures: React.FC = () => (
  <g strokeLinejoin="round" strokeLinecap="round" filter="url(#ink)">
    <path
      d={`M ${W * 0.72} ${H * 0.42} q 14 -8 28 0 l 2 70 q -16 4 -32 0 z`}
      fill="#7cbbab"
      stroke="#15111a"
      strokeWidth={2.8}
    />
  </g>
);

export const Scene: React.FC = () => {
  const frame = useCurrentFrame();
  const list = cams as number[][][];
  // measured camera (world -> screen); identity until gen/track.py has run
  const m = list[Math.min(frame, list.length - 1)] ?? [
    [1, 0, 0],
    [0, 1, 0],
  ];
  const tf = `matrix(${m[0][0]},${m[1][0]},${m[0][1]},${m[1][1]},${m[0][2]},${m[1][2]})`;
  const grainSeed = Math.floor((frame * 24) / cfg.fps); // grain changes per film frame
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        <BrushDefs blur={0.95} />
        <filter id="post" x="0" y="0" width="100%" height="100%" filterUnits="userSpaceOnUse">
          <feGaussianBlur in="SourceGraphic" stdDeviation="0.35" result="soft" />
          <feGaussianBlur in="SourceGraphic" stdDeviation="9" result="big" />
          <feComposite in="soft" in2="big" operator="arithmetic" k1="0" k2="0.88" k3="0.125" k4="0" result="bloom" />
          <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed={grainSeed} result="noise" />
          <feColorMatrix in="noise" type="matrix" values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 1" result="gray" />
          <feComposite in="bloom" in2="gray" operator="arithmetic" k1="0" k2="1" k3="0.07" k4="-0.035" />
        </filter>
        <g filter="url(#post)">
          <g transform={tf}>
            <g filter="url(#worldSoft)">
              <Background />
              <Figures />
            </g>
          </g>
          {/* separately animated layers (birds, waves on their own cycle...) go here, in screen space */}
        </g>
      </svg>
    </AbsoluteFill>
  );
};
