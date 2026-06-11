import Link from "next/link";

export function AppHeader() {
  return (
    <header className="app-header">
      <Link href="/" className="brand">
        <span className="brand-mark">F</span>
        <span>
          <strong>FraudOps</strong>
          <small>Agent workspace</small>
        </span>
      </Link>
      <div className="header-meta">
        <span className="live-dot" />
        Synthetic environment
        <span className="analyst-avatar">MS</span>
      </div>
    </header>
  );
}

