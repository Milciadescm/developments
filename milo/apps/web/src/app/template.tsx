// Re-mounts on every navigation, so each screen enters with a short slide and fade (see .page-in).
export default function Template({ children }: { children: React.ReactNode }) {
  return <div className="page-in">{children}</div>;
}
