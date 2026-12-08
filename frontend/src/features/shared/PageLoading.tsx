import { LoaderCircle } from "lucide-react";
import "./page-loading.css";

export function PageLoading({
  label,
  compact = false,
}: {
  label: string;
  compact?: boolean;
}) {
  return (
    <div
      className={`page-loading${compact ? " is-compact" : ""}`}
      role="status"
      aria-live="polite"
    >
      <LoaderCircle size={compact ? 18 : 24} />
      <span>{label}</span>
    </div>
  );
}
