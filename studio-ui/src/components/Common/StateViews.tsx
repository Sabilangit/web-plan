import React from "react";
import { AlertCircle, CheckCircle2, FolderOpen } from "lucide-react";

export function LoadingState({ message = "Memuat data..." }: { message?: string }) {
  return (
    <div className="panel stack-md" role="status" aria-busy="true" aria-live="polite">
      <div className="skeleton-line skeleton-title" aria-hidden="true" />
      <div className="stack-sm" aria-hidden="true">
        <div className="skeleton-line" />
        <div className="skeleton-line skeleton-block" />
      </div>
      <span className="text-muted">{message}</span>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="panel stack-md empty-state" role="status">
      <div className="empty-state-icon" aria-hidden="true">
        {icon ?? <FolderOpen size={26} />}
      </div>
      <div className="stack-xs empty-state-copy">
        <h3 className="section-title">{title}</h3>
        <p className="text-secondary">{description}</p>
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
      <div className="alert-body">
        <AlertCircle size={18} className="alert-icon" aria-hidden="true" />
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
    <div className="alert alert-success" role="status" aria-live="polite">
      <div className="alert-body">
        <CheckCircle2 size={18} className="alert-icon" aria-hidden="true" />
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
