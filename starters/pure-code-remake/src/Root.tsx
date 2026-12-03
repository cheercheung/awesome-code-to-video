import React from 'react';
import {Composition} from 'remotion';
import cfg from './remake.config.json';
import {Scene} from './Scene';
import {Compare} from './Compare';

export const Root: React.FC = () => (
  <>
    {/* the remake itself, at the reference's size */}
    <Composition id="Remake" component={Scene} width={cfg.width} height={cfg.height} fps={cfg.fps} durationInFrames={cfg.frames} />
    {/* ORIGINAL | 100% CODE side-by-side film */}
    <Composition id="Compare" component={Compare} width={1920} height={1080} fps={cfg.fps} durationInFrames={cfg.frames} />
  </>
);
