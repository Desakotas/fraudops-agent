"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ToolTrace } from "@/components/ToolTrace";
import { api } from "@/lib/api";
import { Investigation, ToolCall } from "@/lib/types";

type Decision = {
  case_id: string;
  action: string;
  status: string;
  write_tool_calls: ToolCall[];
};

export default function MemoReviewPage() {
  const { caseId } = useParams<{ caseId: string }>();
  const router = useRouter();
  const [draft, setDraft] = useState<Investigation | null>(null);
  const [memo, setMemo] = useState("");
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [decision, setDecision] = useState<Decision | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Investigation>(`/api/cases/${caseId}/draft`)
      .then((value) => {
        setDraft(value);
        setMemo(value.agent_output.draft_memo);
      })
      .catch((value) => setError(value.message));
  }, [caseId]);

  async function submit(action: "save" | "edit" | "reject") {
    setBusy(true);
    setError("");
    try {
      const response = await api<Decision>(`/api/cases/${caseId}/decision`, {
        method: "POST",
        body: JSON.stringify({
          action,
          memo,
          tasks: draft?.follow_up_tasks,
        }),
      });
      setDecision(response);
      if (action === "edit") setEditing(false);
      if (action === "reject") {
        setTimeout(() => router.push("/"), 800);
      }
    } catch (value) {
      setError(value instanceof Error ? value.message : "Action failed");
    } finally {
      setBusy(false);
    }
  }

  if (error && !draft) {
    return (
      <main className="memo-shell">
        <div className="panel empty-page">
          <h1>Memo unavailable</h1>
          <p>{error}</p>
          <Link href="/" className="primary-button">Return to queue</Link>
        </div>
      </main>
    );
  }
  if (!draft) {
    return <main className="workspace-loading">Loading approval package…</main>;
  }

  if (decision?.status === "REVIEWED") {
    return (
      <main className="memo-shell">
        <section className="panel success-panel">
          <div className="success-check">✓</div>
          <p className="eyebrow">Write-back complete</p>
          <h1>Case {caseId} is reviewed</h1>
          <p>The approved memo and follow-up tasks were saved, then the case status changed from OPEN to REVIEWED.</p>
          <ToolTrace calls={decision.write_tool_calls} />
          <Link href="/" className="primary-button">Return to alert queue</Link>
        </section>
      </main>
    );
  }

  return (
    <main className="memo-shell">
      <section className="memo-heading">
        <div>
          <Link href={`/alerts/${draft.alert.alert_id}`} className="back-link">
            ← Review workspace
          </Link>
          <p className="eyebrow">Human approval gate</p>
          <h1>Analyst Memo Review</h1>
          <p>{draft.alert.alert_id} · {caseId}</p>
        </div>
        <div className="approval-lock"><span>⌾</span> No write-back until Save</div>
      </section>
      {error && <div className="error-banner">{error}</div>}
      <div className="memo-grid">
        <section className="panel memo-document">
          <div className="document-topline">
            <span>Generated memo</span>
            <span>{draft.model_provider}</span>
          </div>
          {editing ? (
            <textarea
              aria-label="Edit analyst memo"
              value={memo}
              onChange={(event) => setMemo(event.target.value)}
            />
          ) : (
            <div className="memo-text">
              {memo.split("\n").map((line, index) =>
                ["Summary", "Evidence", "Limitations", "Next Steps"].includes(line) ? (
                  <h2 key={index}>{line}</h2>
                ) : (
                  <p key={index}>{line || "\u00a0"}</p>
                ),
              )}
            </div>
          )}
        </section>
        <aside className="memo-sidebar">
          <section className="panel evidence-card">
            <p className="eyebrow">Detected patterns</p>
            {draft.agent_output.detected_patterns.map((pattern) => (
              <div className="evidence-pattern" key={pattern.pattern_name}>
                <strong>{pattern.pattern_name.replaceAll("_", " ")}</strong>
                <p>{pattern.evidence}</p>
                <div>{pattern.transaction_ids.map((id) => <span key={id}>{id}</span>)}</div>
              </div>
            ))}
          </section>
          <section className="panel task-card">
            <p className="eyebrow">Follow-up checklist</p>
            {draft.follow_up_tasks.map((task) => (
              <label key={task.task_id}>
                <input type="checkbox" readOnly />
                <span>{task.title}</span>
              </label>
            ))}
          </section>
          <section className="safety-card">
            <strong>Decision boundary</strong>
            <p>This draft is investigative support only. A human analyst owns the final review.</p>
          </section>
        </aside>
      </div>
      <div className="memo-actions">
        <button
          className="reject-button"
          disabled={busy}
          onClick={() => submit("reject")}
        >
          Reject
        </button>
        {editing ? (
          <button
            className="secondary-button"
            disabled={busy}
            onClick={() => submit("edit")}
          >
            Apply edits
          </button>
        ) : (
          <button className="secondary-button" onClick={() => setEditing(true)}>
            Edit memo
          </button>
        )}
        <button
          className="primary-button"
          disabled={busy || editing}
          onClick={() => submit("save")}
        >
          {busy ? "Saving…" : "Save and mark reviewed"}
        </button>
      </div>
    </main>
  );
}

