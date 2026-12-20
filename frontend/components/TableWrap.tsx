/** Horizontally scrollable region that keyboard users can focus and scroll. */
export default function TableWrap({ label, children }: { label: string; children: React.ReactNode }) {
  return <div className="tablewrap" tabIndex={0} role="region" aria-label={label}>{children}</div>;
}
