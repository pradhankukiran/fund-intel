"use client";

import { useRef, useState } from "react";
import { MessageSquare, Upload } from "lucide-react";
import { QueryInterface } from "@/components/query-interface";
import { EmptyState } from "@/components/empty-state";
import { useSource } from "@/components/source-context";

const SUGGESTIONS = [
  "What are my best performing symbols?",
  "Why was this month worse than last?",
  "Am I too concentrated in any asset?",
  "How has my trading style changed recently?",
];

export default function QueryPage() {
  const { sources, activeSourceId } = useSource();
  const [pendingSuggestion, setPendingSuggestion] = useState<
    { text: string; id: number } | undefined
  >(undefined);
  const suggestionIdRef = useRef(0);

  if (sources.length === 0) {
    return (
      <EmptyState
        icon={Upload}
        title="No data available"
        description="Upload a trading statement first to start querying."
        actionLabel="Go to Upload"
        actionHref="/upload"
      />
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      {activeSourceId && (
        <QueryInterface
          sourceId={activeSourceId}
          initialQuery={pendingSuggestion}
        />
      )}

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {SUGGESTIONS.map((q) => (
          <button
            key={q}
            className="rounded-lg border border-border bg-card p-3 text-left text-xs text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
            onClick={() => {
              suggestionIdRef.current += 1;
              setPendingSuggestion({ text: q, id: suggestionIdRef.current });
            }}
          >
            <MessageSquare className="mb-1.5 h-3 w-3 text-primary" />
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}
