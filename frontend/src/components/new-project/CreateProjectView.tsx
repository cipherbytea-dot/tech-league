"use client";

import { ClaimBoundary } from "@/components/new-project/ClaimBoundary";
import { ConsentSection } from "@/components/new-project/ConsentSection";
import { GoalSection } from "@/components/new-project/GoalSection";
import { ProjectInfoSection } from "@/components/new-project/ProjectInfoSection";
import { UploadSection } from "@/components/new-project/UploadSection";
import { WhatWillBeChecked } from "@/components/new-project/WhatWillBeChecked";
import { useCreateProjectForm } from "@/lib/new-project/useCreateProjectForm";

interface CreateProjectViewProps {
  demo: boolean;
}

export function CreateProjectView({ demo }: CreateProjectViewProps) {
  const form = useCreateProjectForm(demo);

  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-section">
      <header className="max-w-[760px]">
        <h1 className="font-serif text-display-lg-mobile text-primary sm:text-display-lg">
          Buat Proyek Baru
        </h1>
        <p className="mt-gutter-sm max-w-[620px] text-body-lg text-on-surface-variant">
          Unggah panduan dan draf proposal Anda, lalu jelaskan tujuannya — agent
          menyimpulkan skema dan gaya pustaka dari aturan.
        </p>
        {demo ? (
          <p className="mt-1 text-body-sm text-on-surface-variant">
            Mode demo: data sintetis, tanpa memanggil backend.
          </p>
        ) : null}
        <hr className="mt-gutter-lg border-outline-variant" />
      </header>

      <form
        className="mt-gutter-xl grid items-start gap-gutter-lg lg:grid-cols-12"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          void form.submit();
        }}
      >
        <div className="space-y-gutter-lg lg:col-span-8">
          <ProjectInfoSection form={form} />
          <UploadSection form={form} />
          <GoalSection form={form} />
          <ConsentSection form={form} />
        </div>
        <aside className="space-y-gutter-lg lg:col-span-4">
          <WhatWillBeChecked />
          <ClaimBoundary />
        </aside>
      </form>
    </div>
  );
}
