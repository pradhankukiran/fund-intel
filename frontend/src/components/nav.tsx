"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  Upload,
  MessageSquare,
  FileText,
  PanelLeftClose,
  PanelLeft,
} from "lucide-react";
import { useSource } from "@/components/source-context";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Dashboard", icon: BarChart3 },
  { href: "/upload", label: "Upload", icon: Upload },
  { href: "/query", label: "Query", icon: MessageSquare },
  { href: "/tearsheet", label: "Tear Sheet", icon: FileText },
];

interface NavProps {
  collapsed: boolean;
  onToggle: () => void;
}

export function Nav({ collapsed, onToggle }: NavProps) {
  const pathname = usePathname();
  const { sources, activeSourceId, setActiveSourceId } = useSource();

  return (
    <nav
      className={cn(
        "fixed left-0 top-0 z-40 flex h-full flex-col border-r border-sidebar-border bg-sidebar transition-[width] duration-200",
        collapsed ? "w-[52px]" : "w-[220px]"
      )}
    >
      {/* Brand */}
      <div className="flex h-14 shrink-0 items-center gap-2.5 border-b border-sidebar-border px-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary font-mono text-[11px] font-black text-primary-foreground shadow-md">
          FI
        </div>
        {!collapsed && (
          <div>
            <span className="text-sm font-bold tracking-tight text-sidebar-foreground">
              Fund-Intel
            </span>
            <p className="text-[9px] uppercase tracking-[0.2em] text-primary/60">
              Analytics
            </p>
          </div>
        )}
      </div>

      {/* Nav links */}
      <div className="mt-3 space-y-0.5 px-2">
        {links.map(({ href, label, icon: Icon }) => {
          const active = pathname === href;
          const link = (
            <Link
              key={href}
              href={href}
              className={cn(
                "relative flex items-center gap-2.5 rounded-md px-2.5 py-2 text-[13px] transition-colors",
                active
                  ? "bg-primary/10 font-medium text-primary"
                  : "text-muted-foreground hover:bg-sidebar-accent/50 hover:text-sidebar-foreground"
              )}
            >
              {active && (
                <span className="absolute left-0 top-1/2 h-4 w-[3px] -translate-y-1/2 rounded-r-full bg-primary" />
              )}
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span>{label}</span>}
            </Link>
          );

          if (collapsed) {
            return (
              <Tooltip key={href} delayDuration={0}>
                <TooltipTrigger asChild>{link}</TooltipTrigger>
                <TooltipContent side="right" sideOffset={8}>
                  {label}
                </TooltipContent>
              </Tooltip>
            );
          }
          return link;
        })}
      </div>

      {/* Sources */}
      {!collapsed && sources.length > 0 && (
        <div className="mt-6 px-3">
          <div className="mb-2 text-[10px] font-medium uppercase tracking-widest text-muted-foreground">
            Sources
          </div>
          <div className="space-y-0.5">
            {sources.map((s) => (
              <button
                key={s.id}
                onClick={() => setActiveSourceId(s.id)}
                className={cn(
                  "flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-[12px] transition-colors",
                  activeSourceId === s.id
                    ? "bg-sidebar-accent text-sidebar-foreground"
                    : "text-muted-foreground hover:bg-sidebar-accent/50 hover:text-sidebar-foreground"
                )}
              >
                <span
                  className={cn(
                    "h-1.5 w-1.5 shrink-0 rounded-full",
                    activeSourceId === s.id
                      ? "bg-primary"
                      : "bg-muted-foreground/40"
                  )}
                />
                <span className="truncate">{s.filename}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Collapse toggle */}
      <div className="mt-auto border-t border-sidebar-border p-2">
        <button
          onClick={onToggle}
          className="flex w-full items-center justify-center rounded-md p-2 text-muted-foreground transition-colors hover:bg-sidebar-accent hover:text-sidebar-foreground"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? (
            <PanelLeft className="h-4 w-4" />
          ) : (
            <PanelLeftClose className="h-4 w-4" />
          )}
        </button>
      </div>
    </nav>
  );
}
