"use client";

import type { LucideIcon } from "lucide-react";
import { Button } from "@/components/ui/button";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  actionHref?: string;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionLabel,
  onAction,
  actionHref,
}: EmptyStateProps) {
  return (
    <div className="flex h-[60vh] flex-col items-center justify-center gap-4 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10">
        <Icon className="h-7 w-7 text-primary" />
      </div>
      <div>
        <p className="text-base font-semibold text-foreground">{title}</p>
        <p className="mt-1.5 max-w-sm text-sm text-muted-foreground">
          {description}
        </p>
      </div>
      {actionLabel &&
        (actionHref ? (
          <Button asChild className="mt-3">
            <a href={actionHref}>{actionLabel}</a>
          </Button>
        ) : (
          <Button className="mt-3" onClick={onAction}>
            {actionLabel}
          </Button>
        ))}
    </div>
  );
}
