'use client';
// A listing photo, or Milo's own illustration when the owner has not uploaded one yet.
// The illustration is drawn from the listing's id and title: building type, time of day, Caribbean
// details (palms, sea), with slow ambient motion (clouds drift, palms sway, windows light up at dusk).
import { useId } from 'react';

type Scene = 'tower' | 'house' | 'villa' | 'colonial' | 'warehouse' | 'store';
type Mood = 'day' | 'morning' | 'sunset' | 'dusk';

const MOODS: Record<Mood, { sky: [string, string]; sun: string; ground: string; far: string; lit: number }> = {
  day: { sky: ['#4F86EA', '#BFE0FF'], sun: '#FFE28A', ground: '#5E9A5C', far: '#8DB7E8', lit: 0 },
  morning: { sky: ['#7FB2F0', '#FFE3C4'], sun: '#FFD98F', ground: '#679E5E', far: '#A9C7EC', lit: 0.1 },
  sunset: { sky: ['#6C63D8', '#FFB28A'], sun: '#FFCF7A', ground: '#4E8452', far: '#9C8BD8', lit: 0.35 },
  dusk: { sky: ['#1E2A5C', '#7D5FAF'], sun: '#F4F1EC', ground: '#2F5A3B', far: '#3B3F7A', lit: 0.6 },
};
const PASTELS = ['#F6C9A8', '#F4E1A1', '#BFE3D4', '#F5B9B2', '#C9D7F5', '#E8C6EE'];

const hash = (s: string) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
const rng = (seed: number) => () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);

function sceneOf(label = '', business?: boolean): Scene {
  if (business) return 'store';
  if (/nave|solar|zona franca|industrial|bodega/i.test(label)) return 'warehouse';
  if (/colonial|loft/i.test(label)) return 'colonial';
  if (/villa/i.test(label)) return 'villa';
  if (/casa/i.test(label)) return 'house';
  return 'tower';
}

export default function Photo({ seed, src, height, label, business, mood, children, style }:
  { seed: string; src?: string; height: number | string; label?: string; business?: boolean; mood?: Mood; children?: React.ReactNode; style?: React.CSSProperties }) {
  const uid = useId().replace(/:/g, '');
  const h = hash(seed), r = rng(h), scene = sceneOf(label, business);
  const m = MOODS[mood || (['day', 'morning', 'sunset', 'day', 'dusk', 'sunset'] as Mood[])[h % 6]];
  const sea = h % 3 === 0 || scene === 'villa', palms = scene !== 'warehouse' && (scene !== 'tower' || h % 2 === 0);
  const sunX = 60 + r() * 280, sunY = m.lit > 0.5 ? 50 : 40 + r() * 50;
  const win = (x: number, y: number, w: number, hh: number, key: string, base = '#7FA2D9') => {
    const on = r() < m.lit;
    return <rect key={key} x={x} y={y} width={w} height={hh} rx={1.5} fill={on ? '#FFD98A' : base} className={on ? 'lit' : undefined}
      style={on ? { animationDelay: `${(r() * 6).toFixed(2)}s` } : undefined} />;
  };

  const building = () => {
    const wall = m.lit > 0.5 ? '#C9C4D6' : '#F4F1EC';
    switch (scene) {
      case 'tower': {
        const th = 110 + r() * 70, tw = 104, tx = 120 + r() * 40, w2h = th * (0.45 + r() * 0.2), out = [];
        out.push(<rect key="t" x={tx} y={210 - th} width={tw} height={th} rx={3} fill={wall} />);
        out.push(<rect key="tc" x={tx + 6} y={210 - th - 8} width={tw - 12} height={8} rx={2} fill={wall} opacity={0.85} />);
        for (let y = 210 - th + 10; y < 198; y += 18) for (let x = tx + 9; x < tx + tw - 12; x += 16) out.push(win(x, y, 9, 11, `w${x}-${y}`));
        out.push(<rect key="t2" x={tx + tw + 14} y={210 - w2h} width={58} height={w2h} rx={3} fill={wall} opacity={0.88} />);
        for (let y = 210 - w2h + 10; y < 198; y += 18) for (let x = tx + tw + 22; x < tx + tw + 64; x += 15) out.push(win(x, y, 8, 10, `v${x}-${y}`));
        return out;
      }
      case 'house': {
        const roof = ['#C8553D', '#B5654A', '#8A5A44'][h % 3], body = PASTELS[h % PASTELS.length];
        return <>
          <rect x={130} y={148} width={150} height={62} rx={2} fill={body} />
          <polygon points="118,150 205,104 292,150" fill={roof} />
          <rect x={192} y={170} width={24} height={40} rx={3} fill="#7A4E35" />
          {win(146, 164, 30, 22, 'a', '#9CC3EA')}{win(234, 164, 30, 22, 'b', '#9CC3EA')}
          <rect x={240} y={112} width={14} height={24} fill={roof} />
        </>;
      }
      case 'villa': {
        const body = '#FBF8F2';
        return <>
          <rect x={150} y={150} width={180} height={60} rx={2} fill={body} />
          <rect x={140} y={144} width={200} height={8} rx={2} fill="#E5DED2" />
          <rect x={200} y={118} width={90} height={32} rx={2} fill={body} />
          <rect x={194} y={113} width={102} height={6} rx={2} fill="#E5DED2" />
          {win(165, 164, 44, 30, 'a', '#8FC3E6')}{win(222, 164, 44, 30, 'b', '#8FC3E6')}{win(280, 164, 36, 30, 'c', '#8FC3E6')}
          {win(212, 124, 30, 18, 'd', '#8FC3E6')}{win(250, 124, 30, 18, 'e', '#8FC3E6')}
          <rect x={60} y={204} width={120} height={10} rx={5} fill="#5CC6E8" className="pool" />
        </>;
      }
      case 'colonial': {
        const body = PASTELS[h % PASTELS.length], out = [<rect key="b" x={110} y={120} width={190} height={90} fill={body} />,
          <rect key="c" x={106} y={114} width={198} height={8} fill="#F4EFE6" />, <rect key="bal" x={140} y={150} width={130} height={4} fill="#3D3A44" />];
        for (let i = 0; i < 4; i++) out.push(<path key={'ar' + i} d={`M${124 + i * 44} 210 v-26 a14 14 0 0 1 28 0 v26 z`} fill={m.lit > 0.5 ? '#FFD98A' : '#5B4A44'} className={m.lit > 0.5 ? 'lit' : undefined} />);
        for (let i = 0; i < 4; i++) out.push(win(130 + i * 44, 128, 16, 20, 'u' + i, '#7C9CC9'));
        return out;
      }
      case 'warehouse': {
        const out = [<rect key="b" x={70} y={150} width={270} height={60} fill="#D9DEE6" />,
          <path key="r" d="M64 152 Q205 112 346 152 Z" fill="#AEB8C8" />];
        for (let i = 0; i < 4; i++) out.push(<rect key={'d' + i} x={92 + i * 62} y={172} width={40} height={38} fill="#8C97AA" />);
        for (let i = 0; i < 4; i++) out.push(<rect key={'s' + i} x={92 + i * 62} y={176 + (i % 2) * 6} width={40} height={2} fill="#A7B1C2" />);
        out.push(<rect key="t" x={20} y={190} width={40} height={20} rx={3} fill="#E8492A" />);
        return out;
      }
      case 'store': {
        const body = PASTELS[h % PASTELS.length], aw = ['#E8492A', '#1F4FD8', '#1E8E5A', '#B7791F'][h % 4];
        const stripes = [];
        for (let i = 0; i < 9; i++) stripes.push(<rect key={i} x={110 + i * 22} y={136} width={11} height={22} fill={aw} />);
        return <>
          <rect x={110} y={100} width={198} height={110} fill={body} />
          <rect x={130} y={108} width={158} height={22} rx={4} fill="#FFFFFF" opacity={0.9} />
          <rect x={150} y={116} width={118} height={6} rx={3} fill={aw} opacity={0.75} />
          <rect x={110} y={136} width={198} height={22} fill="#FFFFFF" />{stripes}
          <path d="M110 158 h198" stroke={aw} strokeWidth={2} />
          {win(124, 166, 70, 34, 'a', '#9CC3EA')}{win(222, 166, 72, 34, 'b', '#9CC3EA')}
          <rect x={196} y={168} width={22} height={42} fill="#6B4A36" />
        </>;
      }
    }
  };

  const palm = (x: number, s: number, k: string) => (
    <g key={k} className="palm" style={{ animationDelay: `${(r() * 3).toFixed(2)}s` }} transform={`translate(${x} 210) scale(${s})`}>
      <path d="M0 0 C 3 -30 -2 -60 6 -88" stroke="#6E5135" strokeWidth={5} fill="none" strokeLinecap="round" />
      <g transform="translate(6 -88)" fill={m.lit > 0.5 ? '#1F4A35' : '#2E8B57'}>
        <path d="M0 0 C -20 -14 -40 -8 -52 6 C -34 -2 -18 -2 0 0Z" /><path d="M0 0 C 20 -16 42 -10 54 4 C 34 -4 18 -4 0 0Z" />
        <path d="M0 0 C -10 -22 -4 -40 8 -46 C 0 -30 2 -14 0 0Z" /><path d="M0 0 C -28 -2 -40 14 -44 26 C -30 12 -16 6 0 0Z" />
        <path d="M0 0 C 26 0 40 16 42 28 C 28 14 14 6 0 0Z" />
      </g>
    </g>
  );

  return (
    <div className="ph" style={{ height, ...style }}>
      {src ? <img src={src} alt={label || ''} /> : (
        <svg viewBox="0 0 400 240" preserveAspectRatio="xMidYMax slice" role="img" aria-label={label ? 'Ilustración: ' + label : 'Ilustración'}>
          <defs>
            <linearGradient id={'sky' + uid} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={m.sky[0]} /><stop offset="1" stopColor={m.sky[1]} /></linearGradient>
            <radialGradient id={'glow' + uid}><stop offset="0" stopColor={m.sun} stopOpacity=".7" /><stop offset="1" stopColor={m.sun} stopOpacity="0" /></radialGradient>
          </defs>
          <rect width="400" height="240" fill={`url(#sky${uid})`} />
          <g className="sun"><circle cx={sunX} cy={sunY} r={46} fill={`url(#glow${uid})`} /><circle cx={sunX} cy={sunY} r={m.lit > 0.5 ? 13 : 17} fill={m.sun} /></g>
          {m.lit > 0.5 && [0, 1, 2, 3, 4, 5].map(i => <circle key={i} className="lit" cx={30 + r() * 340} cy={12 + r() * 70} r={1.2} fill="#fff" style={{ animationDelay: i * 0.7 + 's' }} />)}
          <g className="cloud" style={{ animationDuration: 38 + (h % 20) + 's' }} opacity={m.lit > 0.5 ? 0.25 : 0.85}>
            <ellipse cx={80} cy={58} rx={34} ry={11} fill="#fff" /><ellipse cx={100} cy={50} rx={22} ry={12} fill="#fff" />
          </g>
          <g className="cloud slow" style={{ animationDuration: 60 + (h % 30) + 's' }} opacity={m.lit > 0.5 ? 0.2 : 0.7}>
            <ellipse cx={290} cy={36} rx={28} ry={8} fill="#fff" /><ellipse cx={306} cy={30} rx={16} ry={9} fill="#fff" />
          </g>
          <path d={`M0 ${sea ? 186 : 176} Q 100 ${sea ? 178 : 150} 200 ${sea ? 184 : 168} T 400 ${sea ? 180 : 160} V 240 H0Z`} fill={m.far} opacity={0.55} />
          {sea && <rect className="sea" x="0" y="190" width="400" height="20" fill={m.lit > 0.5 ? '#2C4F8C' : '#3FA9D8'} opacity={0.75} />}
          {building()}
          {palms && palm(sea ? 40 : 60, 0.8 + (h % 3) * 0.1, 'p1')}
          {palms && h % 2 === 0 && palm(358, 0.7, 'p2')}
          <rect y="208" width="400" height="32" fill={m.ground} />
          <rect y="208" width="400" height="3" fill="#000" opacity={0.08} />
        </svg>
      )}
      {children}
    </div>
  );
}
