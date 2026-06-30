import { cn } from "../../utils/cn";

export function Progress({ value, className }: { value: number; className?: string }) {
  const width = Math.max(0, Math.min(value, 100));
  return (
    <div className={cn("h-2.5 w-full overflow-hidden rounded-full bg-muted", className)}>
      <div
        className="h-full rounded-full bg-primary transition-all"
        style={{ width: `${width}%` }}
      />
    </div>
  );
}
