"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { StatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";
import { Alert } from "@/lib/types";

export default function AlertQueuePage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Alert[]>("/api/alerts")
      .then(setAlerts)
      .catch((value) => setError(value.message))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(
    () =>
      alerts.filter((alert) =>
        `${alert.alert_id} ${alert.trigger_type} ${alert.status}`
          .toLowerCase()
          .includes(query.toLowerCase()),
      ),
    [alerts, query],
  );

  return (
    <main className="page-shell">
      <section className="page-heading">
        <div>
          <p className="eyebrow">Investigation operations</p>
          <h1>Alert Queue</h1>
          <p>Prioritized synthetic alerts awaiting analyst review.</p>
        </div>
        <div className="queue-summary">
          <span><strong>{alerts.filter((a) => a.status === "OPEN").length}</strong> open</span>
          <span><strong>{alerts.filter((a) => a.risk_score >= 80).length}</strong> high risk</span>
        </div>
      </section>

      <section className="panel queue-panel">
        <div className="table-toolbar">
          <div className="search-box">
            <span>⌕</span>
            <input
              aria-label="Search alerts"
              placeholder="Search alert, type, or status"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
          <span className="table-count">{filtered.length} alerts</span>
        </div>
        {error && <div className="error-banner">{error}</div>}
        {loading ? (
          <div className="loading-state">Loading alert queue…</div>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Alert</th>
                  <th>Trigger</th>
                  <th>Risk</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {filtered.map((alert) => (
                  <tr
                    key={alert.alert_id}
                    className={alert.alert_id === "A-1027" ? "featured-row" : ""}
                  >
                    <td>
                      <strong>{alert.alert_id}</strong>
                      <small>{alert.account_id}</small>
                    </td>
                    <td>
                      <span className="trigger-label">
                        {alert.trigger_type.replaceAll("_", " ")}
                      </span>
                    </td>
                    <td>
                      <span className={`risk-score risk-${alert.risk_score >= 80 ? "high" : alert.risk_score >= 60 ? "medium" : "low"}`}>
                        {alert.risk_score}
                      </span>
                    </td>
                    <td><StatusBadge status={alert.status} /></td>
                    <td>{new Date(alert.created_at).toLocaleString()}</td>
                    <td>
                      <Link className="review-link" href={`/alerts/${alert.alert_id}`}>
                        Review <span>→</span>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <p className="synthetic-note">
        Demo environment · All identities and transactions are synthetic
      </p>
    </main>
  );
}

