export type Alert = {
  alert_id: string;
  case_id: string;
  customer_id: string;
  account_id: string;
  trigger_type: string;
  risk_score: number;
  status: string;
  created_at: string;
  rule: { rule_id: string; name: string; description: string };
  rule_lineage: { kind: string; label: string }[];
};

export type Transaction = {
  transaction_id: string;
  from_account_id: string;
  to_account_id: string;
  amount: number;
  currency: string;
  timestamp: string;
  channel: string;
};

export type ToolCall = {
  tool: string;
  status: "completed" | "failed";
  detail: string;
  timestamp: string;
};

export type AgentOutput = {
  alert_id: string;
  case_id: string;
  summary: string;
  detected_patterns: {
    pattern_name: string;
    evidence: string;
    transaction_ids: string[];
  }[];
  risk_explanation: string;
  limitations: string;
  recommended_next_steps: string[];
  draft_memo: string;
  requires_human_approval: boolean;
};

export type Investigation = {
  alert: Alert;
  customer: Record<string, string>;
  account: Record<string, string | number>;
  transactions: Transaction[];
  related_accounts: Record<string, string>[];
  previous_cases: Record<string, unknown>[];
  graph_features: {
    in_degree: number;
    out_degree: number;
    total_inflow: number;
    total_outflow: number;
    inflow_outflow_ratio: number | null;
    median_pass_through_hours: number | null;
    repeated_amount_count: number;
    detected_patterns: string[];
    evidence_transaction_ids: string[];
  };
  agent_output: AgentOutput;
  follow_up_tasks: {
    task_id: string;
    title: string;
    status: string;
  }[];
  tool_calls: ToolCall[];
  model_provider: string;
  approval_state: string;
};

export type AlertContext = {
  alert: Alert;
  customer: Record<string, string>;
  account: Record<string, string | number>;
  transactions: Transaction[];
  related_accounts: Record<string, string>[];
  case: Record<string, unknown>;
};

