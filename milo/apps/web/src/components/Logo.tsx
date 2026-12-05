export default function Logo({ size = 32 }: { size?: number }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
      <svg width={size} height={size} viewBox="0 0 96 96" aria-hidden="true"><rect width="96" height="96" rx="26" fill="#1F4FD8" /><path d="M24 46 L48 26 L72 46 V70 a4 4 0 0 1 -4 4 H28 a4 4 0 0 1 -4 -4 Z" fill="#FFFFFF" /><circle cx="48" cy="52" r="7" fill="#E8492A" /></svg>
      <b style={{ fontFamily: 'var(--display)', fontSize: size * 0.8, letterSpacing: -0.5 }}>milo</b>
    </span>
  );
}
