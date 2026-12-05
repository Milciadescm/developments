// A listing photo, or Milo's own drawing when the owner has not uploaded one yet.
const SKIES = [['#6F8FE8', '#F7A58F'], ['#4F7BE0', '#BFD7F2'], ['#8E7CE0', '#FBC8A8'], ['#3E6CCF', '#9FD0EE'], ['#7AA2F0', '#FFE0B8']];
const BIZ = [['#F6D7AE', '#E8B98A'], ['#CFE0FF', '#9DB8F2'], ['#FFE3B0', '#F2BE6A'], ['#D5EAF0', '#9CCBDB'], ['#E2F3E6', '#A8D8B4'], ['#FBE0D6', '#F2A98F'], ['#EFEBFF', '#C4B5F5']];
const hash = (s: string) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);

export default function Photo({ seed, src, height, label, business, children, style }:
  { seed: string; src?: string; height: number | string; label?: string; business?: boolean; children?: React.ReactNode; style?: React.CSSProperties }) {
  const h = hash(seed), sk = (business ? BIZ : SKIES)[h % (business ? BIZ.length : SKIES.length)], tall = 45 + (h % 30);
  return (
    <div className="ph" style={{ height, background: `linear-gradient(${business ? 135 : 180}deg, ${sk[0]}, ${sk[1]})`, ...style }}>
      {src ? <img src={src} alt={label || ''} /> : business ? null : <>
        <span className="bld" style={{ left: '30%', width: '40%', height: tall + '%' }} />
        <span className="bld" style={{ left: '74%', width: '18%', height: tall * 0.6 + '%', opacity: 0.8 }} />
        <span className="grass" />
      </>}
      {children}
    </div>
  );
}
