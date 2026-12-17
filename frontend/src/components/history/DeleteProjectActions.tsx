interface DeleteProjectActionsProps {
  confirmed: boolean;
  pending: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

export function DeleteProjectActions({
  confirmed,
  pending,
  onClose,
  onConfirm,
}: DeleteProjectActionsProps) {
  return (
    <div className="flex flex-col-reverse gap-2 border-t border-outline-variant bg-surface-container-low px-5 py-3 sm:flex-row sm:justify-end">
      <button
        className="rounded-full border border-outline-variant bg-surface-container-lowest px-4 py-2 text-label-md text-on-surface hover:bg-surface-container-low"
        onClick={onClose}
        type="button"
      >
        Batal
      </button>
      <button
        className="rounded-full bg-error px-4 py-2 text-label-md text-on-error transition-colors duration-100 ease-out hover:bg-error/90 disabled:cursor-not-allowed disabled:opacity-50"
        disabled={!confirmed || pending}
        onClick={onConfirm}
        type="button"
      >
        {pending ? "Menghapus…" : "Hapus Permanen"}
      </button>
    </div>
  );
}
