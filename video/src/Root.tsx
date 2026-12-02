import React from 'react';
import {Composition} from 'remotion';
import {Ep} from './Ep';
import data from './data/current.json';

export const Root: React.FC = () => (
  <Composition
    id="Ep"
    component={Ep}
    width={1080}
    height={1920}
    fps={data.fps}
    durationInFrames={Math.max(1, Math.ceil(data.durasi * data.fps))}
    defaultProps={{showSafeZone: false}}
  />
);
