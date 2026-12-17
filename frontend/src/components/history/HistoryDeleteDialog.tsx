import { DeleteProjectDialog } from "@/components/history/DeleteProjectDialog";

interface HistoryDeleteDialogProps {
  open: boolean;
  projectTitle: string;
  pending: boolean;
  onClose: () => void;
  onConfirm: () => Promise<void>;
}

export function HistoryDeleteDialog({
  open,
  projectTitle,
  pending,
  onClose,
  onConfirm,
}: HistoryDeleteDialogProps) {
  if (!open) {
    return null;
  }
  return (
    <DeleteProjectDialog
      onClose={onClose}
      onConfirm={onConfirm}
      pending={pending}
      projectTitle={projectTitle}
    />
  );
}
