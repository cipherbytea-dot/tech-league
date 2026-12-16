import {
  IconBan,
  IconCheckCircle,
  IconClock,
  IconShield,
  IconUser,
} from "@/components/icons";
import {
  stageCards,
  type ApprovalGateData,
  type ApprovalStageState,
} from "@/lib/approvals/model";

interface StageCardsProps {
  data: ApprovalGateData;
}

function cardClasses(state: ApprovalStageState): string {
  if (state === "done") {
    return "border-success bg-success-container/40";
  }
  if (state === "rejected") {
    return "border-error bg-error-container/40";
  }
  if (state === "active") {
    return "border-primary bg-surface-container-low";
  }
  return "border-outline-variant bg-surface-container-lowest";
}

function statusClasses(state: ApprovalStageState): string {
  if (state === "done") {
    return "text-success";
  }
  if (state === "rejected") {
    return "text-error";
  }
  if (state === "active") {
    return "text-primary";
  }
  return "text-on-surface-variant";
}

function StageIcon({
  state,
  index,
}: {
  state: ApprovalStageState;
  index: number;
}) {
  const className = "size-4";
  if (state === "done") {
    return <IconCheckCircle className={className} />;
  }
  if (state === "rejected") {
    return <IconBan className={className} />;
  }
  if (state === "pending") {
    return <IconClock className={className} />;
  }
  return index === 0 ? (
    <IconUser className={className} />
  ) : (
    <IconShield className={className} />
  );
}

export function StageCards({ data }: StageCardsProps) {
  return (
    <div className="grid gap-gutter-md md:grid-cols-2">
      {stageCards(data).map((stage, index) => (
        <article
          className={`rounded-md border px-gutter-md py-3 ${cardClasses(stage.state)}`}
          key={stage.key}
        >
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <span className="rounded-sm border border-current/20 bg-surface-container-lowest/70 p-1.5 text-primary">
                <StageIcon index={index} state={stage.state} />
              </span>
              <h2 className="text-label-lg text-on-surface">{stage.title}</h2>
            </div>
            <span
              className={`shrink-0 font-mono text-mono-sm ${statusClasses(stage.state)}`}
            >
              {stage.statusLabel}
            </span>
          </div>
          <p className="mt-2 pl-9 text-body-sm text-on-surface-variant">
            {stage.description}
          </p>
        </article>
      ))}
    </div>
  );
}
