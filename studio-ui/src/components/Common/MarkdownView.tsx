import React, { useEffect, useId, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

function MermaidDiagram({ chart }: { chart: string }) {
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const [svg, setSvg] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    const renderChart = async () => {
      try {
        if (typeof window === "undefined" || typeof document === "undefined") {
          setFailed(true);
          return;
        }
        // Skip heavy DOM/SVG layout in jsdom test environments where getBBox is absent
        if (typeof SVGElement !== "undefined" && !("getBBox" in SVGElement.prototype)) {
          setFailed(true);
          return;
        }
        const mermaidMod = await import("mermaid");
        const mermaid = mermaidMod.default;
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          theme: "neutral",
          fontFamily: "inherit",
        });
        const rendered = await mermaid.render(`mmd_${uid}_${Date.now()}`, chart.trim());
        if (active) {
          setSvg(rendered.svg);
          setFailed(false);
        }
      } catch {
        if (active) {
          setFailed(true);
        }
      }
    };
    void renderChart();
    return () => {
      active = false;
    };
  }, [chart, uid]);

  if (svg && !failed) {
    return (
      <div className="mermaid-diagram-wrap" data-testid="mermaid-diagram">
        <div
          className="mermaid-svg"
          // Mermaid runs with securityLevel: "strict" (DOMPurify-sanitized SVG)
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      </div>
    );
  }

  return (
    <div className="mermaid-fallback">
      <div className="text-xs" style={{ marginBottom: 6 }}>
        Diagram Mermaid
      </div>
      <pre className="code-block">{chart}</pre>
    </div>
  );
}

export function MarkdownView({ content }: { content: string }) {
  return (
    <div className="markdown-body">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code({ className, children, ...props }) {
            const match = /language-(\w+)/.exec(className || "");
            const raw = String(children).replace(/\n$/, "");
            if (match && match[1].toLowerCase() === "mermaid") {
              return <MermaidDiagram chart={raw} />;
            }
            return (
              <code className={className} {...props}>
                {children}
              </code>
            );
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
