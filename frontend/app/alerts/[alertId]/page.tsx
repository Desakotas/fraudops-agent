"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { RuleLineage } from "@/components/RuleLineage";
import { StatusBadge } from "@/components/StatusBadge";
import { ToolTrace } from "@/components/ToolTrace";
import { TransactionGraph } from "@/components/TransactionGraph";
import { api } from "@/lib/api";
import { AlertContext, Investigation } from "@/lib/types";

function Fact({
  label,
  value,
}: {
  label: string;
  value: string | number | undefined;
}) {
  return (
    <div className="fact">
      <span>{label}</span>
      <strong>{value ?? "—"}</strong>
    </div>
  );
}

export default function AlertReviewPage() {
  const { alertId } = useParams<{ alertId: string }>();
  const [context, setContext] = useState<AlertContext | null>(null);
  const [result, setResult] = useState<Investigation | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api<AlertContext>(`/api/alerts/${alertId}/context`)
      .then(setContext)
      .catch((value) => setError(value.message))
      .finally(() => setLoading(false));
  }, [alertId]);

  async function runInvestigation() {
    setRunning(true);
    setError("");
    try {
      const investigation = await api<Investigation>(
        `/api/alerts/${alertId}/investigate`,
        { method: "POST" },
      );
      setResult(investigation);
    } catch (value) {
      setError(value instanceof Error ? value.message : "Investigation failed");
    } finally {
      setRunning(false);
    }
  }

  if (loading) {
    return <main className="workspace-loading">Preparing review workspace…</main>;
  }
  if (!context) {
    return <main className="workspace-loading">{error || "Alert not found"}</main>;
  }

  const { alert, customer, account, transactions } = context;
  return (
    <main className="review-shell">
      <section className="review-heading">
        <div>
          <Link href="/" className="back-link">← Alert queue</Link>
          <div className="title-row">
            <h1>{alert.alert_id}</h1>
            <StatusBadge status={alert.status} />
            <span className="risk-pill">Risk {alert.risk_score}</span>
          </div>
          <p>{alert.rule.name} · {alert.trigger_type.replaceAll("_", " ")}</p>
        </div>
        <button
          className="primary-button"
          onClick={runInvestigation}
          disabled={running}
        >
          {running ? <span className="spinner" /> : <span>✦</span>}
          {running ? "Investigating…" : result ? "Run again" : "Run agent review"}
        </button>
      </section>
      {error && <div className="error-banner">{error}</div>}

      <div className="workspace-grid">
        <aside className="workspace-column left-column">
          <section className="panel compact-panel">
            <div className="panel-title"><span>01</span><h2>Alert</h2></div>
            <Fact label="Trigger type" value={alert.trigger_type.replaceAll("_", " ")} />
            <Fact label="Rule" value={alert.rule.rule_id} />
            <Fact label="Created" value={new Date(alert.created_at).toLocaleString()} />
          </section>
          <section className="panel compact-panel">
            <div className="panel-title"><span>02</span><h2>Customer</h2></div>
            <Fact label="Name" value={customer.name} />
            <Fact label="Customer ID" value={customer.customer_id} />
            <Fact label="KYC risk" value={customer.kyc_risk} />
            <Fact label="Occupation" value={customer.occupation} />
          </section>
          <section className="panel compact-panel">
            <div className="panel-title"><span>03</span><h2>Account</h2></div>
            <Fact label="Account ID" value={account.account_id} />
            <Fact label="Type" value={account.account_type} />
            <Fact label="Status" value={account.status} />
            <Fact
              label="Expected volume"
              value={`$${Number(account.expected_monthly_volume).toLocaleString()}`}
            />
          </section>
        </aside>

        <section className="workspace-column center-column">
          <section className="panel graph-panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">Network view</p>
                <h2>Transaction Graph</h2>
              </div>
              <span className="panel-kicker">{transactions.length} linked transfers</span>
            </div>
            <TransactionGraph
              accountId={String(account.account_id)}
              transactions={transactions}
            />
          </section>

          {result && (
            <section className="feature-grid">
              {[
                ["In degree", result.graph_features.in_degree],
                ["Out degree", result.graph_features.out_degree],
                ["Total inflow", `$${result.graph_features.total_inflow.toLocaleString()}`],
                ["Total outflow", `$${result.graph_features.total_outflow.toLocaleString()}`],
                ["Flow ratio", result.graph_features.inflow_outflow_ratio ?? "—"],
                ["Median delay", `${result.graph_features.median_pass_through_hours ?? "—"} hrs`],
              ].map(([label, value]) => (
                <div className="feature-card" key={label}>
                  <span>{label}</span><strong>{value}</strong>
                </div>
              ))}
            </section>
          )}

          <section className="panel transaction-panel">
            <div className="panel-header">
              <div><p className="eyebrow">Evidence</p><h2>Transactions</h2></div>
            </div>
            <div className="transaction-list">
              {transactions.map((tx) => (
                <div className="transaction-row" key={tx.transaction_id}>
                  <span className={tx.from_account_id === account.account_id ? "direction out" : "direction in"}>
                    {tx.from_account_id === account.account_id ? "↗" : "↘"}
                  </span>
                  <span>
                    <strong>{tx.transaction_id}</strong>
                    <small>{tx.from_account_id} → {tx.to_account_id}</small>
                  </span>
                  <span>
                    <strong>${tx.amount.toLocaleString()}</strong>
                    <small>{new Date(tx.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</small>
                  </span>
                </div>
              ))}
            </div>
          </section>

          <section className="panel lineage-panel">
            <div className="panel-header">
              <div><p className="eyebrow">RuleDNA</p><h2>Rule Lineage</h2></div>
              <span className="panel-kicker">Why this alert exists</span>
            </div>
            <RuleLineage lineage={alert.rule_lineage} />
          </section>
        </section>

        <aside className="workspace-column right-column">
          <section className="panel agent-panel">
            <div className="agent-heading">
              <div className="agent-orb">✦</div>
              <span><p className="eyebrow">Gemini + Google ADK</p><h2>Agent Review</h2></span>
            </div>
            {!result ? (
              <div className="agent-empty">
                <div className="empty-rings"><span>✦</span></div>
                <h3>Ready to investigate</h3>
                <p>The agent will retrieve evidence, compute graph features, and draft an analyst memo.</p>
                <ul>
                  <li>Read-only evidence collection</li>
                  <li>Deterministic graph analysis</li>
                  <li>Human approval before write-back</li>
                </ul>
              </div>
            ) : (
              <>
                <div className="approval-banner">
                  <span>Human approval required</span>
                  <small>No database writes have occurred</small>
                </div>
                <div className="agent-section">
                  <h3>Findings</h3>
                  <p>{result.agent_output.summary}</p>
                  <div className="pattern-chips">
                    {result.graph_features.detected_patterns.map((pattern) => (
                      <span key={pattern}>{pattern.replaceAll("_", " ")}</span>
                    ))}
                  </div>
                </div>
                <div className="agent-section">
                  <h3>Tool activity</h3>
                  <ToolTrace calls={result.tool_calls} />
                </div>
                <div className="memo-preview">
                  <span>Draft memo</span>
                  <p>{result.agent_output.draft_memo.slice(0, 360)}…</p>
                </div>
                <Link
                  href={`/cases/${alert.case_id}/memo`}
                  className="primary-button full-button"
                >
                  Review memo <span>→</span>
                </Link>
                <p className="model-label">{result.model_provider}</p>
              </>
            )}
          </section>
        </aside>
      </div>
    </main>
  );
}

