import { TrackingNotice } from "@/components/tracking/TrackingNotice";

interface LoadStatusNoticesProps {
  hasRun: boolean;
  loadError: string | null;
  loading: boolean;
  onRetry: () => void;
}

/**
 * Satu tempat untuk tiga keadaan pemuatan awal: memuat, gagal, dan belum ada
 * pemeriksaan. Urutannya penting supaya galat tidak tertutup keadaan kosong.
 */
export function LoadStatusNotices({
  hasRun,
  loadError,
  loading,
  onRetry,
}: LoadStatusNoticesProps) {
  if (loading) {
    return <TrackingNotice kind="loading" />;
  }
  if (loadError) {
    return <TrackingNotice kind="error" message={loadError} onRetry={onRetry} />;
  }
  if (!hasRun) {
    return <TrackingNotice kind="empty" />;
  }
  return null;
}
