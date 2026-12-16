import { formatFileSize } from "@/lib/approvals/format";
import { buildReadiness, type ApprovalGateData } from "@/lib/approvals/model";

interface ReadinessCardProps {
  data: ApprovalGateData;
}

export function ReadinessCard({ data }: ReadinessCardProps) {
  const readiness = buildReadiness(data);

  return (
    <section className="card-surface p-gutter-md sm:p-gutter-lg">
      <h2 className="font-serif text-headline-md text-on-surface">
        Ringkasan Berkas Akhir
      </h2>
      <div className="mt-4 space-y-2 border-t border-outline-variant pt-3 text-body-sm">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <span className="text-on-surface-variant">Kesiapan syarat wajib</span>
          <span
            className={`font-mono text-mono-md tabular-nums ${
              readiness.complete ? "text-success" : "text-error"
            }`}
          >
            {readiness.requiredDone} / {readiness.requiredTotal} selesai
          </span>
        </div>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <span className="text-on-surface-variant">
            {readiness.referenceHeading}
          </span>
          <span className="font-mono text-mono-sm tabular-nums text-success">
            {readiness.referenceText}
          </span>
        </div>
      </div>

      <div className="mt-4 border-t border-outline-variant pt-3">
        <p className="text-body-sm text-on-surface-variant">
          Keluaran setelah disahkan
        </p>
        {readiness.outputFiles.length > 0 ? (
          <ul className="mt-1 space-y-1 font-mono text-mono-sm text-on-surface">
            {readiness.outputFiles.map((file) => (
              <li key={file} className="break-all">
                {file}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-1 text-body-sm text-on-surface-variant">
            Belum ada berkas final yang tercatat.
          </p>
        )}
        {data.finalPackage ? (
          <p className="mt-2 break-all font-mono text-mono-sm text-on-surface-variant">
            Paket: {data.finalPackage.filename} (
            {formatFileSize(data.finalPackage.size_bytes)})
          </p>
        ) : null}
      </div>
    </section>
  );
}
