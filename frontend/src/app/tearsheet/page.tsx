"use client";

import { useEffect, useRef, useState } from "react";
import { Download, FileText, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/empty-state";
import { useSource } from "@/components/source-context";
import { getTearSheetPreviewUrl, getTearSheetDownloadUrl } from "@/lib/api";

export default function TearSheetPage() {
  const { sources, activeSourceId } = useSource();
  const [previewHtml, setPreviewHtml] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const iframeRef = useRef<HTMLIFrameElement>(null);

  useEffect(() => {
    if (activeSourceId === null) return;
    // Initial fetch-triggered setStates; see https://react.dev/reference/react/useEffect
    /* eslint-disable react-hooks/set-state-in-effect */
    setLoading(true);
    setPreviewHtml(null);
    setError(null);
    /* eslint-enable react-hooks/set-state-in-effect */
    fetch(getTearSheetPreviewUrl(activeSourceId))
      .then((res) => {
        if (!res.ok) throw new Error(`Preview failed: ${res.status}`);
        return res.json();
      })
      .then((data) => setPreviewHtml(data.html))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load preview"))
      .finally(() => setLoading(false));
  }, [activeSourceId]);

  // Write HTML into iframe when it changes
  useEffect(() => {
    if (!previewHtml || !iframeRef.current) return;
    const doc = iframeRef.current.contentDocument;
    if (doc) {
      doc.open();
      doc.write(previewHtml);
      doc.close();
    }
  }, [previewHtml]);

  if (sources.length === 0) {
    return (
      <EmptyState
        icon={Upload}
        title="No data available"
        description="Upload a trading statement first to generate a tear sheet."
        actionLabel="Go to Upload"
        actionHref="/upload"
      />
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      {/* Actions */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <FileText className="h-4 w-4" />
          <span>Investor-ready one-page performance summary</span>
        </div>
        {activeSourceId && (
          <Button asChild>
            <a
              href={getTearSheetDownloadUrl(activeSourceId)}
              target="_blank"
              rel="noopener noreferrer"
            >
              <Download className="mr-2 h-4 w-4" />
              Download PDF
            </a>
          </Button>
        )}
      </div>

      {/* Preview */}
      {loading && (
        <Card>
          <CardContent className="p-6">
            <div className="space-y-4">
              <Skeleton className="h-6 w-48" />
              <Skeleton className="h-[700px] w-full rounded-lg" />
            </div>
          </CardContent>
        </Card>
      )}

      {error && !loading && (
        <Card>
          <CardContent className="flex h-64 items-center justify-center p-6">
            <p className="text-sm text-muted-foreground">{error}</p>
          </CardContent>
        </Card>
      )}

      {previewHtml && !loading && (
        <Card className="overflow-hidden shadow-lg">
          <CardHeader className="pb-2">
            <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
              Preview
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <iframe
              ref={iframeRef}
              title="Tear Sheet Preview"
              className="h-[750px] w-full border-0"
              sandbox="allow-same-origin"
            />
          </CardContent>
        </Card>
      )}
    </div>
  );
}
