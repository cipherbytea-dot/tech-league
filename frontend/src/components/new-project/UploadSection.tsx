"use client";

import { FileField } from "@/components/new-project/FileField";
import { NewProjectSection } from "@/components/new-project/NewProjectSection";
import { ACCEPTED_UPLOAD_TYPES } from "@/lib/new-project/constants";
import type { UseCreateProjectFormResult } from "@/lib/new-project/useCreateProjectForm";

interface UploadSectionProps {
  form: UseCreateProjectFormResult;
}

export function UploadSection({ form }: UploadSectionProps) {
  const { errors, setField, values } = form;

  return (
    <NewProjectSection
      description="Siapkan panduan resmi (opsional jika aturan sudah tersimpan) dan draf proposal Anda."
      step={2}
      title="Unggah Berkas"
    >
      <div className="grid gap-gutter-md sm:grid-cols-2">
        <FileField
          accept={ACCEPTED_UPLOAD_TYPES}
          badge="PDF / Word"
          badgeTone="neutral"
          description="Pakai aturan tersimpan, atau unggah panduan baru jika ada revisi resmi."
          error={errors.guideFile}
          fileName={values.guideFile?.name ?? null}
          fileSize={values.guideFile?.size ?? null}
          id="project-guide"
          label="Panduan Proposal"
          onSelect={(file) => setField("guideFile", file)}
        />
        <FileField
          accept={ACCEPTED_UPLOAD_TYPES}
          badge="Disarankan Word"
          description="Format Word (.docx) agar margin, huruf, dan spasi diukur pasti. PDF hanya perkiraan."
          error={errors.draftFile}
          fileName={values.draftFile?.name ?? null}
          fileSize={values.draftFile?.size ?? null}
          id="project-draft"
          label="Draf Proposal"
          onSelect={(file) => setField("draftFile", file)}
        />
      </div>
    </NewProjectSection>
  );
}
