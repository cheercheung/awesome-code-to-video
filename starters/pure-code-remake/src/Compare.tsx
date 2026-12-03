import React from 'react';
import {AbsoluteFill, Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import cfg from './remake.config.json';
import codeLines from './codeLines.json';
import {Scene} from './Scene';

// ORIGINAL | 100% CODE side-by-side film (1920x1080):
// titles + rule on top, both panels in sync with no cuts, scene label bottom-left,
// real source code scrolling bottom-right, progress bar at the bottom, and a mid-shot
// wipe that swaps the code side to its wireframe (same SVG, fills off, strokes only).

const CYAN = '#5ee0f7';
const GOLD = '#f2c46d';
const WHITE = '#efece6';
const SANS = '"Helvetica Neue", Helvetica, Arial, sans-serif';
const MONO = 'Menlo, "SF Mono", Consolas, monospace';
const BOX = {w: 916, h: 736, top: 155, left: 32, right: 972};

const WIRE_CSS = `
.wire path, .wire ellipse, .wire rect, .wire polygon, .wire circle, .wire polyline, .wire line {
  fill: none !important; stroke: ${CYAN} !important; stroke-width: 1px !important;
  vector-effect: non-scaling-stroke; opacity: 1 !important; filter: none !important;
}
.wire g { filter: none !important; opacity: 1 !important; }
.wire > div { background: transparent !important; }
.wire .brushstroke path, .wire .brushstroke polygon, .wire .brushstroke polyline { stroke-opacity: 0.16 !important; }
`;

type CodeFile = {file: string; total: number; lines: [number, string][]};
const FLAT = (codeLines as unknown as CodeFile[]).flatMap((f) => f.lines.map(([n, t]) => ({file: f.file, total: f.total, n, t})));

const Title: React.FC<{text: string; color: string; x: number; rule: string}> = ({text, color, x, rule}) => (
  <div style={{position: 'absolute', left: x, top: 46, width: BOX.w}}>
    <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 76, color, letterSpacing: -1, lineHeight: 1}}>{text}</div>
    <div style={{marginTop: 16, height: 2, background: rule}} />
  </div>
);

const CodeStrip: React.FC<{frame: number}> = ({frame}) => {
  if (FLAT.length < 3) return null;
  const cur = 1 + (Math.floor(frame / 2) % (FLAT.length - 2));
  const shown = [FLAT[cur - 1], FLAT[cur], FLAT[cur + 1]];
  const colorize = (t: string) =>
    t.split(/(\b[A-Za-z_]\w*(?=\())/).map((p, i) => (
      <span key={i} style={{color: i % 2 ? CYAN : '#e6e8ec'}}>
        {p}
      </span>
    ));
  return (
    <div style={{position: 'absolute', left: BOX.right, top: 912, width: BOX.w, fontFamily: MONO}}>
      <div style={{fontSize: 21, color: CYAN, fontWeight: 600, marginBottom: 10}}>
        {shown[1].file} <span style={{color: '#8a8f99', margin: '0 12px'}}>·</span> {shown[1].total} lines
      </div>
      {shown.map((l, i) => (
        <div key={i} style={{display: 'flex', fontSize: 23, lineHeight: '34px', whiteSpace: 'pre', overflow: 'hidden'}}>
          <div style={{width: 6, background: i === 1 ? CYAN : 'transparent', marginRight: 14}} />
          <div style={{width: 56, textAlign: 'right', color: i === 1 ? '#e6e8ec' : '#6c717b', marginRight: 30}}>{l.n}</div>
          <div>{colorize(l.t)}</div>
        </div>
      ))}
    </div>
  );
};

export const Compare: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames: N} = useVideoConfig();
  // fit the reference into each 916x736 panel box
  const s = Math.min(BOX.w / cfg.width, BOX.h / cfg.height);
  const pw = cfg.width * s;
  const ph = cfg.height * s;
  const top = BOX.top + (BOX.h - ph) / 2;
  const dx = (BOX.w - pw) / 2;

  // wireframe wipe, proportional to the shot length
  const [in0, in1, out0, out1] = [0.26, 0.44, 0.59, 0.77].map((k) => Math.round(N * k));
  const ease = Easing.inOut(Easing.cubic);
  const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease} as const;
  const edge = frame < out0 ? interpolate(frame, [in0, in1], [0, pw], clamp) : interpolate(frame, [out0, out1], [pw, 0], clamp);
  const wireOn = frame >= in0 && frame < out1;
  const wireLeft = frame < out0 ? 0 : pw - edge; // colour returns from the left
  const wireRight = frame < out0 ? edge : pw;
  const lineX = frame < out0 ? edge : pw - edge;
  const accent = wireOn ? GOLD : CYAN;

  const scaled: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: cfg.width, height: cfg.height, transform: `scale(${s})`, transformOrigin: '0 0'};

  return (
    <AbsoluteFill style={{background: '#050507'}}>
      <style>{WIRE_CSS}</style>
      <Title text="ORIGINAL" color={WHITE} x={BOX.left} rule="#3a3a40" />
      <Title text={cfg.codeTitle} color={accent} x={BOX.right} rule={accent} />

      <div style={{position: 'absolute', left: BOX.left + dx, top, width: pw, height: ph, overflow: 'hidden'}}>
        <OffthreadVideo src={staticFile('reference.mp4')} style={{width: pw, height: ph}} />
      </div>

      <div style={{position: 'absolute', left: BOX.right + dx, top, width: pw, height: ph, overflow: 'hidden'}}>
        <div style={scaled}>
          <Scene />
        </div>
        {wireOn && wireRight > wireLeft ? (
          <div
            className="wire"
            style={{
              position: 'absolute',
              inset: 0,
              clipPath: `inset(0 ${pw - wireRight}px 0 ${wireLeft}px)`,
              backgroundColor: '#04070d',
              backgroundImage:
                'repeating-linear-gradient(0deg, rgba(94,224,247,0.08) 0 1px, transparent 1px 46px), repeating-linear-gradient(90deg, rgba(94,224,247,0.08) 0 1px, transparent 1px 46px)',
            }}
          >
            <div style={scaled}>
              <Scene />
            </div>
          </div>
        ) : null}
        {wireOn ? <div style={{position: 'absolute', top: 0, bottom: 0, left: lineX - 1, width: 2, background: GOLD, boxShadow: `0 0 14px ${GOLD}`}} /> : null}
      </div>

      <div style={{position: 'absolute', left: BOX.left, top: 912, fontFamily: MONO, fontSize: 21, color: '#9a9ea6', letterSpacing: 2}}>
        SCENE <span style={{marginLeft: 18}}>{cfg.sceneLabel}</span>
      </div>
      <div style={{position: 'absolute', left: BOX.left, top: 958, fontFamily: SANS, fontSize: 46, color: WHITE, fontWeight: 500}}>{cfg.sceneName}</div>

      <CodeStrip frame={frame} />

      <div style={{position: 'absolute', left: BOX.left, right: 32, top: 1054, height: 2, background: '#26262c'}} />
      <div style={{position: 'absolute', left: BOX.left, top: 1053, height: 4, width: (1920 - 64) * (frame / Math.max(1, N - 1)), background: WHITE}} />
    </AbsoluteFill>
  );
};
