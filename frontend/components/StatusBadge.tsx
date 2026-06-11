export function StatusBadge({ status }: { status: string }) {
  const className = status.toLowerCase().replace("_", "-");
  return <span className={`status-badge ${className}`}>{status}</span>;
}

