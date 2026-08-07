import * as React from "react";

import { cn } from "@/lib/utils";

export interface EmptyStateProps extends React.ComponentProps<"div"> {
  icon?: React.ComponentType<{ className?: string }>;
  title: string;
  description?: string;
}

function EmptyState({ icon: Icon, title, description, className, children, ...props }: EmptyStateProps) {
  return (
    <div
      data-slot="empty-state"
      className={cn(
        "flex flex-col items-center gap-2 rounded-lg border border-dashed border-border py-12 text-center text-muted-foreground",
        className,
      )}
      {...props}
    >
      {Icon ? <Icon className="size-8" /> : null}
      <p className="font-medium text-foreground">{title}</p>
      {description ? <p className="max-w-sm text-sm">{description}</p> : null}
      {children}
    </div>
  );
}

export { EmptyState };
