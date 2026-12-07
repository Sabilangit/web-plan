import React, { useMemo } from "react";
import { AlertTriangle, ArrowRight, GitBranch } from "lucide-react";

interface TraceNode {
  node_id: string;
  kind: string;
  path: string;
}

interface TraceEdge {
  from?: string;
  source?: string;
  to?: string;
  target?: string;
  relation?: string;
}

interface TraceabilityGraphProps {
  nodes: TraceNode[];
  edges: TraceEdge[];
  onOpenDocument?: (relativePath: string) => void;
}

const COLUMNS: Array<{ key: string; title: string; kinds: string[] }> = [
  { key: "goal", title: "1. Tujuan (Goal)", kinds: ["goal", "persona"] },
  { key: "feature", title: "2. Fitur & Alur", kinds: ["feature", "flow"] },
  { key: "page", title: "3. Halaman & UI", kinds: ["page", "component"] },
  { key: "tech", title: "4. Data, API & Keamanan", kinds: ["entity", "table", "api", "endpoint", "security", "decision"] },
  { key: "test", title: "5. Kriteria Uji", kinds: ["acceptance", "test", "criterion"] },
];

export function TraceabilityGraph({ nodes, edges, onOpenDocument }: TraceabilityGraphProps) {
  const { grouped, linkedIds, connectionsByNode } = useMemo(() => {
    const linked = new Set<string>();
    const connMap = new Map<string, string[]>();
    for (const e of edges) {
      const src = e.from || e.source || "";
      const dst = e.to || e.target || "";
      if (src) linked.add(src);
      if (dst) linked.add(dst);
      if (src && dst) {
        connMap.set(src, [...(connMap.get(src) || []), dst]);
      }
    }

    const buckets: Record<string, TraceNode[]> = {};
    for (const col of COLUMNS) buckets[col.key] = [];
    for (const n of nodes) {
      const k = (n.kind || "").toLowerCase();
      const col =
        COLUMNS.find((c) => c.kinds.some((ck) => k.includes(ck))) ||
        COLUMNS[3];
      buckets[col.key].push(n);
    }
    return { grouped: buckets, linkedIds: linked, connectionsByNode: connMap };
  }, [nodes, edges]);

  const orphanCount = nodes.filter((n) => edges.length > 0 && !linkedIds.has(n.node_id)).length;

  return (
    <div className="stack-md" data-testid="traceability-visual-graph">
      <div className="row-between">
        <div className="row-wrap text-secondary">
          <GitBranch size={15} color="var(--accent-primary)" aria-hidden="true" />
          <span>
            <strong>{nodes.length}</strong> elemen • <strong>{edges.length}</strong> relasi
          </span>
        </div>
        {orphanCount > 0 && (
          <span className="badge badge-warning">
            <AlertTriangle size={12} aria-hidden="true" />
            {orphanCount} elemen belum terhubung
          </span>
        )}
      </div>

      <div className="trace-columns">
        {COLUMNS.map((col) => {
          const items = grouped[col.key] || [];
          return (
            <div key={col.key} className="trace-col stack-xs">
              <div className="trace-col-title">{col.title}</div>
              {items.length === 0 ? (
                <div className="text-xs" style={{ padding: "8px 4px" }}>
                  —
                </div>
              ) : (
                items.map((node) => {
                  const isOrphan = edges.length > 0 && !linkedIds.has(node.node_id);
                  const targets = connectionsByNode.get(node.node_id) || [];
                  return (
                    <button
                      key={node.node_id}
                      type="button"
                      className={`trace-node-card ${isOrphan ? "is-orphan" : ""}`}
                      onClick={() => onOpenDocument?.(node.path)}
                    >
                      <div className="row-between">
                        <strong className="mono-text text-xs">{node.node_id}</strong>
                        {isOrphan && (
                          <span className="text-danger text-xs" title="Belum terhubung ke dokumen lain">
                            !
                          </span>
                        )}
                      </div>
                      <span className="text-xs" style={{ opacity: 0.85 }}>
                        {node.path}
                      </span>
                      {targets.length > 0 && (
                        <span className="text-xs mono-text" style={{ color: "var(--accent-primary)" }}>
                          <ArrowRight size={10} style={{ verticalAlign: "middle" }} />{" "}
                          {targets.slice(0, 3).join(", ")}
                          {targets.length > 3 ? ` +${targets.length - 3}` : ""}
                        </span>
                      )}
                    </button>
                  );
                })
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
