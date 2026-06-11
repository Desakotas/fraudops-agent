import { ToolCall } from "@/lib/types";

export function ToolTrace({ calls }: { calls: ToolCall[] }) {
  return (
    <div className="tool-trace">
      {calls.map((call, index) => (
        <div className="tool-call" key={`${call.tool}-${index}`}>
          <span className={`trace-icon ${call.status}`}>
            {call.status === "completed" ? "✓" : "!"}
          </span>
          <span>
            <strong>{call.tool}</strong>
            <small>{call.detail}</small>
          </span>
        </div>
      ))}
    </div>
  );
}

