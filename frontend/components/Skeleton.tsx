/** Placeholder bars while loading; the parent should set aria-busy. */
export default function Skeleton({ lines = 3, height }: { lines?: number; height?: number }) {
  return (
    <div className="stack" aria-hidden="true" style={{ gap: 12 }}>
      {Array.from({ length: lines }, (_, i) => <div key={i} className="skel" style={{ width: i === lines - 1 ? "60%" : "100%", height }} />)}
    </div>
  );
}
