"use client";

import { usePathname } from "next/navigation";
import { Database } from "lucide-react";
import { useSource } from "@/components/source-context";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const pageTitles: Record<string, string> = {
  "/": "Dashboard",
  "/upload": "Upload",
  "/query": "Query",
  "/tearsheet": "Tear Sheet",
};

const pageDescriptions: Record<string, string> = {
  "/": "Portfolio analytics & risk metrics",
  "/upload": "Import trading statements",
  "/query": "Natural language analysis",
  "/tearsheet": "Investor-ready reports",
};

export function HeaderBar() {
  const pathname = usePathname();
  const { sources, activeSourceId, setActiveSourceId } = useSource();
  const title = pageTitles[pathname] ?? "Fund-Intel";
  const description = pageDescriptions[pathname] ?? "";

  return (
    <header className="flex h-12 shrink-0 items-center justify-between border-b border-border bg-card/50 px-5 backdrop-blur-sm">
      <div>
        <h1 className="text-sm font-semibold text-foreground">{title}</h1>
        <p className="text-[10px] text-muted-foreground">{description}</p>
      </div>

      <div className="flex items-center gap-3">
        {sources.length > 0 && (
          <div className="flex items-center gap-2">
            <Database className="h-3.5 w-3.5 text-primary/70" />
            <Select
              value={activeSourceId?.toString() ?? ""}
              onValueChange={(v) => setActiveSourceId(Number(v))}
            >
              <SelectTrigger className="h-7 w-auto min-w-[140px] border-border bg-secondary text-xs">
                <SelectValue placeholder="Select source" />
              </SelectTrigger>
              <SelectContent>
                {sources.map((s) => (
                  <SelectItem key={s.id} value={s.id.toString()}>
                    {s.filename}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}
      </div>
    </header>
  );
}
