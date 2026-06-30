import { useState, type ReactNode } from "react";

import { cn } from "../../utils/cn";

type TabItem = {
  key: string;
  label: string;
  content: ReactNode;
};

export function Tabs({
  items,
  defaultKey,
}: {
  items: TabItem[];
  defaultKey?: string;
}) {
  const [active, setActive] = useState(defaultKey ?? items[0]?.key);
  const current = items.find((item) => item.key === active) ?? items[0];

  return (
    <div className="space-y-4">
      <div className="inline-flex rounded-lg border border-border bg-muted p-1">
        {items.map((item) => (
          <button
            key={item.key}
            type="button"
            className={cn(
              "rounded-md px-3 py-1.5 text-sm font-medium transition",
              active === item.key
                ? "bg-background text-foreground shadow"
                : "text-muted-foreground hover:text-foreground",
            )}
            onClick={() => setActive(item.key)}
          >
            {item.label}
          </button>
        ))}
      </div>
      <div>{current?.content}</div>
    </div>
  );
}
