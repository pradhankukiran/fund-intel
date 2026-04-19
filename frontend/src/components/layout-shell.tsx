"use client";

import { useCallback, useEffect, useState } from "react";
import { SourceProvider } from "@/components/source-context";
import { Nav } from "@/components/nav";
import { HeaderBar } from "@/components/header-bar";
import { TooltipProvider } from "@/components/ui/tooltip";

const STORAGE_KEY = "fi-sidebar-collapsed";

export function LayoutShell({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    // Next.js SSR has no localStorage; sync after mount.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (localStorage.getItem(STORAGE_KEY) === "true") setCollapsed(true);
  }, []);

  const toggle = useCallback(() => {
    setCollapsed((prev) => {
      localStorage.setItem(STORAGE_KEY, String(!prev));
      return !prev;
    });
  }, []);

  return (
    <TooltipProvider delayDuration={0}>
      <SourceProvider>
        <div className="flex min-h-screen">
          <Nav collapsed={collapsed} onToggle={toggle} />
          <div
            className="flex flex-1 flex-col transition-[margin] duration-200"
            style={{ marginLeft: collapsed ? 52 : 220 }}
          >
            <HeaderBar />
            <main className="flex-1 p-6">{children}</main>
          </div>
        </div>
      </SourceProvider>
    </TooltipProvider>
  );
}
