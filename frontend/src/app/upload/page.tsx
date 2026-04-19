"use client";

import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { FileUpload } from "@/components/file-upload";
import { useSource } from "@/components/source-context";

export default function UploadPage() {
  const router = useRouter();
  const { sources, refresh } = useSource();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Card className="border-border bg-card">
        <CardHeader>
          <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
            File Upload
          </CardTitle>
        </CardHeader>
        <CardContent>
          <FileUpload
            onUploadComplete={() => {
              refresh();
            }}
          />
        </CardContent>
      </Card>

      {sources.length > 0 && (
        <div className="flex justify-center">
          <Button onClick={() => router.push("/")}>View Dashboard</Button>
        </div>
      )}

      <Card className="border-border bg-card">
        <CardHeader>
          <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
            Supported Formats
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm text-muted-foreground">
          <div>
            <div className="font-medium text-foreground">MT5 HTML Statement</div>
            <p className="text-xs">
              Export from MetaTrader 5: Account &rarr; History &rarr; Right-click
              &rarr; Save as Detailed Report
            </p>
          </div>
          <div>
            <div className="font-medium text-foreground">CSV / TSV</div>
            <p className="text-xs">
              Generic trade logs with columns: Ticket, Symbol, Type, Volume, Open
              Time, Close Time, Open Price, Close Price, Commission, Swap, Profit
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
