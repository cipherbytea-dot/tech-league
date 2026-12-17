import { StatusBadge } from "@/components/tracking/StatusBadge";
import type { MonitoringAlertView } from "@/lib/history/model";

interface MonitoringAlertsProps {
  alerts: MonitoringAlertView[];
  acknowledging: boolean;
  onAcknowledge: (alertId: string) => void;
}

export function MonitoringAlerts({
  alerts,
  acknowledging,
  onAcknowledge,
}: MonitoringAlertsProps) {
  if (alerts.length === 0) {
    return null;
  }
  return (
    <div className="mt-gutter-md space-y-2">
      {alerts.map((alert) => (
        <div
          className="flex flex-col gap-2 rounded-md border border-warning bg-warning-container px-gutter-md py-3 text-body-sm text-on-warning-container sm:flex-row sm:items-center sm:justify-between"
          key={alert.id}
        >
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge tone="warning">{alert.kindLabel}</StatusBadge>
              <span className="font-mono text-mono-sm">{alert.createdAtLabel}</span>
            </div>
            <p className="mt-1">{alert.message}</p>
          </div>
          {alert.acknowledged ? (
            <span className="shrink-0 font-mono text-mono-sm">
              Diakui {alert.acknowledgedLabel}
            </span>
          ) : (
            <button
              className="shrink-0 self-start rounded-full border border-current px-3 py-1.5 text-label-md transition-colors duration-100 ease-out hover:bg-surface-container-lowest disabled:opacity-60 sm:self-auto"
              disabled={acknowledging}
              onClick={() => onAcknowledge(alert.id)}
              type="button"
            >
              {acknowledging ? "Memproses..." : "Akui Peringatan"}
            </button>
          )}
        </div>
      ))}
    </div>
  );
}
