"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Bot, User, ChevronDown, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Skeleton } from "@/components/ui/skeleton";
import { postQuery } from "@/lib/api";
import type { QueryResponse, ToolCall } from "@/lib/types";

interface Message {
  role: "user" | "assistant";
  content: string;
  toolCalls?: ToolCall[];
  tradeIds?: number[];
}

function ToolCallDetails({ call }: { call: ToolCall }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="rounded-md border border-border bg-secondary/30 text-xs">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-1.5 p-2 text-left transition-colors hover:bg-secondary/50"
      >
        {open ? <ChevronDown className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}
        <span className="font-mono text-primary">{call.tool_name}</span>
        <span className="text-muted-foreground">
          ({Object.keys(call.input).join(", ")})
        </span>
      </button>
      {open && (
        <div className="border-t border-border p-2">
          <div className="mb-1 text-muted-foreground">Input:</div>
          <pre className="mb-2 overflow-x-auto text-foreground/80">
            {JSON.stringify(call.input, null, 2)}
          </pre>
          <div className="mb-1 text-muted-foreground">Result:</div>
          <pre className="overflow-x-auto text-foreground/80">
            {JSON.stringify(call.result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

export function QueryInterface({
  sourceId,
  initialQuery,
}: {
  sourceId: number;
  initialQuery?: { text: string; id: number };
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    if (initialQuery) {
      submitQuery(initialQuery.text);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQuery?.id]);

  const submitQuery = async (query: string) => {
    const trimmed = query.trim();
    if (!trimmed || loading) return;

    const userMsg: Message = { role: "user", content: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res: QueryResponse = await postQuery(userMsg.content, sourceId);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          toolCalls: res.tool_calls,
          tradeIds: res.source_trade_ids,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Error: ${err instanceof Error ? err.message : "Query failed"}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-[600px] flex-col rounded-lg border border-border bg-card">
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
            Ask questions about your trading data
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}>
            {msg.role === "assistant" && (
              <Bot className="mt-1 h-5 w-5 shrink-0 text-primary" />
            )}
            <div
              className={`max-w-[80%] space-y-2 ${
                msg.role === "user"
                  ? "rounded-lg bg-primary/10 p-3 text-sm text-foreground"
                  : "text-sm text-foreground/90"
              }`}
            >
              <div className="whitespace-pre-wrap">{msg.content}</div>
              {msg.toolCalls && msg.toolCalls.length > 0 && (
                <div className="space-y-1.5 pt-1">
                  <div className="text-xs font-medium text-muted-foreground">
                    Audit Trail
                  </div>
                  {msg.toolCalls.map((tc, j) => (
                    <ToolCallDetails key={j} call={tc} />
                  ))}
                </div>
              )}
              {msg.tradeIds && msg.tradeIds.length > 0 && (
                <div className="text-xs text-muted-foreground">
                  Referenced {msg.tradeIds.length} trades
                </div>
              )}
            </div>
            {msg.role === "user" && (
              <User className="mt-1 h-5 w-5 shrink-0 text-muted-foreground" />
            )}
          </div>
        ))}
        {loading && (
          <div className="flex gap-3">
            <Bot className="mt-1 h-5 w-5 shrink-0 text-primary" />
            <div className="space-y-2 py-1">
              <Skeleton className="h-3 w-48" />
              <Skeleton className="h-3 w-36" />
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      <div className="border-t border-border p-3">
        <div className="flex gap-2">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submitQuery(input);
              }
            }}
            placeholder="Ask about your trading performance..."
            className="min-h-[44px] resize-none border-border bg-secondary/30 text-sm"
            rows={1}
          />
          <Button
            onClick={() => submitQuery(input)}
            disabled={loading || !input.trim()}
            size="icon"
            className="shrink-0"
            aria-label="Send message"
          >
            <Send className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
