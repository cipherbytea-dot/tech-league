import type { ReactNode } from "react";

interface NewProjectSectionProps {
  step: number;
  title: string;
  description: string;
  children: ReactNode;
}

export function NewProjectSection({
  step,
  title,
  description,
  children,
}: NewProjectSectionProps) {
  return (
    <section className="card-surface p-gutter-lg sm:p-gutter-xl">
      <h2 className="font-serif text-headline-md text-primary">
        {step}. {title}
      </h2>
      <p className="mt-1 max-w-[560px] text-body-sm text-on-surface-variant">
        {description}
      </p>
      <div className="mt-gutter-lg">{children}</div>
    </section>
  );
}
