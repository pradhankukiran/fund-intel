"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { getSources } from "@/lib/api";
import type { DataSource } from "@/lib/types";

interface SourceContextValue {
  sources: DataSource[];
  activeSourceId: number | null;
  setActiveSourceId: (id: number) => void;
  isLoading: boolean;
  refresh: () => Promise<void>;
}

const SourceContext = createContext<SourceContextValue | null>(null);

export function SourceProvider({ children }: { children: ReactNode }) {
  const [sources, setSources] = useState<DataSource[]>([]);
  const [activeSourceId, setActiveSourceId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refresh = useCallback(async () => {
    setIsLoading(true);
    try {
      const s = await getSources();
      setSources(s);
      if (s.length > 0 && activeSourceId === null) {
        setActiveSourceId(s[0].id);
      }
    } catch (err) {
      console.error("Failed to load sources:", err);
    } finally {
      setIsLoading(false);
    }
  }, [activeSourceId]);

  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <SourceContext.Provider
      value={{ sources, activeSourceId, setActiveSourceId, isLoading, refresh }}
    >
      {children}
    </SourceContext.Provider>
  );
}

export function useSource() {
  const ctx = useContext(SourceContext);
  if (!ctx) throw new Error("useSource must be used within SourceProvider");
  return ctx;
}
