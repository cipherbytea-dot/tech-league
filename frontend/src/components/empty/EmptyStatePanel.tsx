import Link from "next/link";
import type { ComponentType, SVGProps } from "react";

interface EmptyStatePanelProps {
  icon: ComponentType<SVGProps<SVGSVGElement>>;
  title: string;
  body: string;
}

/**
 * Kartu empty state bersama untuk akun yang belum punya proyek: satu ikon,
 * satu penjelasan singkat, dan satu ajakan membuat proyek.
 */
export function EmptyStatePanel({ icon: Icon, title, body }: EmptyStatePanelProps) {
  return (
    <div className="mx-auto w-full max-w-[1280px] px-page-margin py-gutter-xl">
      <section className="card-surface animate-slide-in-8 px-gutter-lg py-8 text-center">
        <div className="mx-auto max-w-[768px]">
          <span className="animate-float-soft mx-auto flex size-12 items-center justify-center rounded-md border border-outline-variant bg-surface-container-low">
            <Icon className="size-6 text-primary" />
          </span>
          <h1 className="mt-6 font-serif text-[22px] font-bold leading-[28px] tracking-[-0.3px]">
            {title}
          </h1>
          <p className="mx-auto mt-1 max-w-[560px] text-body-md text-on-surface-variant">
            {body}
          </p>
          <Link
            className="mt-6 inline-flex items-center gap-2 rounded bg-primary px-[22px] py-[9px] text-label-lg text-on-primary transition-colors duration-100 ease-out hover:bg-primary-container"
            href="/projects/new"
          >
            <span aria-hidden="true" className="text-[16px] leading-none">
              +
            </span>
            Buat Proyek
          </Link>
        </div>
      </section>
    </div>
  );
}
