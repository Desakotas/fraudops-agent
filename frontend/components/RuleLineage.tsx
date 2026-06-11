export function RuleLineage({
  lineage,
}: {
  lineage: { kind: string; label: string }[];
}) {
  return (
    <div className="lineage">
      {lineage.map((item, index) => (
        <div className="lineage-item" key={item.label}>
          <span className={`lineage-node ${item.kind}`} />
          <span>
            <small>{item.kind}</small>
            <strong>{item.label}</strong>
          </span>
          {index < lineage.length - 1 && <i />}
        </div>
      ))}
    </div>
  );
}

