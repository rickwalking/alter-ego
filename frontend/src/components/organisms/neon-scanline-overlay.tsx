export function NeonScanlineOverlay(): React.ReactElement {
  return (
    <div
      className="neon-decoration fixed inset-0 pointer-events-none"
      style={{
        zIndex: 50,
        background:
          "repeating-linear-gradient(0deg, transparent, transparent 2px, rgb(var(--rgb-accent) / 0.012) 2px, rgb(var(--rgb-accent) / 0.012) 4px)",
      }}
      aria-hidden="true"
    />
  );
}
