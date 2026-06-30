import { CheckCircle2, LoaderCircle, CircleDashed } from "lucide-react";

import { cn } from "../../utils/cn";

export type TimelineStep = {
  label: string;
  status: "done" | "active" | "pending";
  detail?: string;
};

export function Timeline({ steps }: { steps: TimelineStep[] }) {
  return (
    <ol className="space-y-4">
      {steps.map((step, index) => (
        <li key={step.label} className="flex gap-3">
          <div className="mt-0.5">
            {step.status === "done" && <CheckCircle2 className="size-5 text-emerald-400" />}
            {step.status === "active" && (
              <LoaderCircle className="size-5 animate-spin text-sky-400" />
            )}
            {step.status === "pending" && (
              <CircleDashed className="size-5 text-muted-foreground" />
            )}
          </div>
          <div
            className={cn(
              "rounded-lg border border-border p-3",
              step.status === "active" && "bg-sky-500/10",
            )}
          >
            <p className="text-sm font-medium">{index + 1}. {step.label}</p>
            {step.detail ? <p className="text-xs text-muted-foreground">{step.detail}</p> : null}
          </div>
        </li>
      ))}
    </ol>
  );
}
