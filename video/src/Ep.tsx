import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import data from './data/current.json';

// Zona aman 1080x1920 (UI TikTok/Reels/Shorts menutup atas, bawah, dan sisi).
export const SAFE = {top: 250, bottom: 480, left: 120, right: 120};

const FONT = 'Inter, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
const PALET: [string, string][] = [
  ['#1e1b4b', '#4338ca'],
  ['#0f172a', '#0e7490'],
  ['#3b0764', '#a21caf'],
  ['#052e16', '#15803d'],
  ['#431407', '#c2410c'],
  ['#1e293b', '#475569'],
];

type Token = {t: string; mulai: number; selesai: number};
type Adegan = {no: number; teks: string; mulai: number; selesai: number; token: Token[]; gambar?: string};

const Adegan: React.FC<{a: Adegan}> = ({a}) => {
  const frame = useCurrentFrame(); // waktu lokal adegan
  const {fps, durationInFrames} = useVideoConfig();
  const t = frame / fps + a.mulai; // waktu absolut (detik), dikunci ke timing kata
  const [c1, c2] = PALET[(a.no - 1) % PALET.length];
  const masuk = spring({frame, fps, durationInFrames: 8, config: {damping: 200}});
  const denyut = 1 + 0.06 * Math.sin(frame / 12);

  return (
    <AbsoluteFill style={{background: `linear-gradient(160deg, ${c1}, ${c2})`}}>
      {a.gambar ? (
        <>
          <Img
            src={staticFile(a.gambar)}
            style={{
              position: 'absolute',
              left: 0,
              top: 0,
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              transform: `scale(${1 + 0.1 * (frame / Math.max(1, durationInFrames))})`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              left: 0,
              top: 0,
              right: 0,
              bottom: 0,
              background:
                'linear-gradient(180deg, rgba(0,0,0,0.35) 0%, rgba(0,0,0,0.10) 40%, rgba(0,0,0,0.78) 100%)',
            }}
          />
        </>
      ) : (
        <div
          style={{
            position: 'absolute',
            left: 540 - 260,
            top: 560,
            width: 520,
            height: 520,
            borderRadius: '50%',
            background: 'rgba(255,255,255,0.10)',
            transform: `scale(${denyut * (0.9 + 0.1 * masuk)})`,
          }}
        />
      )}
      <div
        style={{
          position: 'absolute',
          left: SAFE.left,
          right: SAFE.right,
          bottom: SAFE.bottom,
          textAlign: 'center',
          opacity: masuk,
          transform: `translateY(${(1 - masuk) * 30}px)`,
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 84,
          lineHeight: 1.25,
          color: '#fff',
          textShadow: '0 4px 18px rgba(0,0,0,0.55)',
        }}
      >
        {a.token.map((k, i) => {
          const berikut = a.token[i + 1]?.mulai ?? a.selesai;
          const aktif = t >= k.mulai && t < berikut;
          const sudah = t >= k.mulai;
          return (
            <span
              key={i}
              style={{
                display: 'inline-block',
                marginRight: 22,
                color: aktif ? '#fde047' : '#fff',
                opacity: sudah ? 1 : 0.55,
                transform: `scale(${aktif ? 1.08 : 1})`,
              }}
            >
              {k.t}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const Ep: React.FC<{showSafeZone?: boolean}> = ({showSafeZone = false}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const adegan = data.adegan as Adegan[];
  const progres = interpolate(frame, [0, durationInFrames], [0, 100]);

  return (
    <AbsoluteFill style={{backgroundColor: '#0b0b14', fontFamily: FONT}}>
      <Audio src={staticFile('vo.mp3')} />

      {adegan.map((a) => {
        const from = Math.round(a.mulai * fps);
        const dur = Math.max(1, Math.round(a.selesai * fps) - from);
        return (
          <Sequence key={a.no} from={from} durationInFrames={dur}>
            <Adegan a={a} />
          </Sequence>
        );
      })}

      {/* judul kecil + progres, di dalam zona aman atas */}
      <div
        style={{
          position: 'absolute',
          top: SAFE.top,
          left: SAFE.left,
          right: SAFE.right,
          color: 'rgba(255,255,255,0.85)',
          fontSize: 36,
          fontWeight: 700,
          letterSpacing: 1,
        }}
      >
        Psikologi Sehari-hari · {data.ep}
        <div style={{marginTop: 16, height: 8, borderRadius: 4, background: 'rgba(255,255,255,0.25)'}}>
          <div style={{width: `${progres}%`, height: '100%', borderRadius: 4, background: '#fde047'}} />
        </div>
      </div>

      {showSafeZone && (
        <>
          <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: SAFE.top, background: 'rgba(255,0,0,0.28)'}} />
          <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: SAFE.bottom, background: 'rgba(255,0,0,0.28)'}} />
          <div style={{position: 'absolute', left: 0, top: SAFE.top, bottom: SAFE.bottom, width: SAFE.left, background: 'rgba(255,0,0,0.28)'}} />
          <div style={{position: 'absolute', right: 0, top: SAFE.top, bottom: SAFE.bottom, width: SAFE.right, background: 'rgba(255,0,0,0.28)'}} />
        </>
      )}
    </AbsoluteFill>
  );
};
