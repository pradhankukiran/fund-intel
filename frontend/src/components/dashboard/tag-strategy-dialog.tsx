"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { tagStrategy } from "@/lib/api";

// Common allocator strategy labels. Users can also type a custom tag.
const COMMON_TAGS = ["momentum", "mean-reversion", "breakout", "carry", "arb"];

interface TagStrategyDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  tradeIds: number[];
  onTagged?: (updated: number, strategy: string) => void;
}

export function TagStrategyDialog({
  open,
  onOpenChange,
  tradeIds,
  onTagged,
}: TagStrategyDialogProps) {
  const [selected, setSelected] = useState<string>(COMMON_TAGS[0]);
  const [custom, setCustom] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const effective = (custom.trim() || selected).trim();
  const disabled = submitting || tradeIds.length === 0 || effective.length === 0;

  async function onSubmit() {
    setSubmitting(true);
    setError(null);
    try {
      const { updated } = await tagStrategy(tradeIds, effective);
      onTagged?.(updated, effective);
      setCustom("");
      onOpenChange(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to tag trades");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Tag strategy</DialogTitle>
          <DialogDescription>
            Apply a strategy tag to{" "}
            <span className="font-medium text-foreground">
              {tradeIds.length}
            </span>{" "}
            selected trade{tradeIds.length === 1 ? "" : "s"}.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="space-y-2">
            <div
              role="radiogroup"
              aria-label="Common strategies"
              className="flex flex-wrap gap-2"
            >
              {COMMON_TAGS.map((tag) => {
                const active = tag === selected && custom.trim().length === 0;
                return (
                  <button
                    key={tag}
                    type="button"
                    role="radio"
                    aria-checked={active}
                    onClick={() => {
                      setSelected(tag);
                      setCustom("");
                    }}
                    className={
                      "border px-2.5 py-1 text-xs transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring " +
                      (active
                        ? "border-primary bg-primary/10 text-primary"
                        : "border-border bg-background text-muted-foreground hover:border-muted-foreground/40")
                    }
                  >
                    {tag}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="space-y-1">
            <label
              htmlFor="custom-tag"
              className="text-xs font-medium text-muted-foreground"
            >
              Or type a custom tag
            </label>
            <Input
              id="custom-tag"
              value={custom}
              onChange={(e) => setCustom(e.target.value)}
              placeholder="e.g. gamma-scalp"
              maxLength={100}
              autoComplete="off"
            />
          </div>

          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
        </div>

        <DialogFooter>
          <Button
            type="button"
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={submitting}
          >
            Cancel
          </Button>
          <Button type="button" onClick={onSubmit} disabled={disabled}>
            {submitting && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />}
            Apply tag
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
