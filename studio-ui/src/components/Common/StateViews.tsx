import React from "react";
import { AlertCircle, CheckCircle2, FolderOpen, Loader2 } from "lucide-react";

export function LoadingState({ message = "Memuat data..." }: { message?: string }) {
  return (
    <div className="panel row-wrap" role="status" aria-live="polite">
      <Loader2 size={18} className="spin" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="panel stack-md" style={{ textAlign: "center", alignItems: "center", padding: "36px 24px" }}>
      <FolderOpen size={32} color="var(--ink-muted)" />
      <div className="stack-sm" style={{ maxWidth: 480 }}>
        <h3 style={{ margin: 0 }}>{title}</h3>
        <p style={{ margin: 0, color: "var(--ink-secondary)" }}>{description}</p>
      </div>
      {action}
    </div>
  );
}

export function ErrorBanner({
  message,
  onRetry,
  onDismiss,
}: {
  message: string;
  onRetry?: () => void;
  onDismiss?: () => void;
}) {
  return (
    <div className="alert alert-error" role="alert">
      <div className="row-wrap" style={{ alignItems: "flex-start" }}>
        <AlertCircle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
        <span>{message}</span>
      </div>
      <div className="row-wrap">
        {onRetry && (
          <button type="button" className="btn btn-sm" onClick={onRetry}>
            Coba Lagi
          </button>
        )}
        {onDismiss && (
          <button type="button" className="btn btn-ghost btn-sm" onClick={onDismiss}>
            Tutup
          </button>
        )}
      </div>
    </div>
  );
}

export function SuccessBanner({ message, onDismiss }: { message: string; onDismiss?: () => void }) {
  return (
    <div className="alert alert-success" role="status">
      <div className="row-wrap" style={{ alignItems: "flex-start" }}>
        <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: 2 }} />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button type="button" className="btn btn-ghost btn-sm" onClick={onDismiss}>
          Tutup
        </button>
      )}
    </div>
  );
}
