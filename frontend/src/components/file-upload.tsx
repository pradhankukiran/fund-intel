"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, CheckCircle, AlertCircle } from "lucide-react";
import { uploadFile } from "@/lib/api";
import type { UploadResponse } from "@/lib/types";

interface FileUploadProps {
  onUploadComplete?: (result: UploadResponse) => void;
}

export function FileUpload({ onUploadComplete }: FileUploadProps) {
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<UploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback(
    async (accepted: File[]) => {
      if (accepted.length === 0) return;
      setUploading(true);
      setError(null);
      setResult(null);

      try {
        const res = await uploadFile(accepted[0]);
        setResult(res);
        onUploadComplete?.(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Upload failed");
      } finally {
        setUploading(false);
      }
    },
    [onUploadComplete]
  );

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    onDrop,
    accept: {
      "text/html": [".html", ".htm"],
      "text/csv": [".csv"],
      "text/tab-separated-values": [".tsv"],
    },
    maxSize: 50 * 1024 * 1024,
    maxFiles: 1,
  });

  const rejectionError = fileRejections.length > 0
    ? fileRejections[0].errors.map((e) => e.message).join(", ")
    : null;

  return (
    <div className="space-y-4">
      <div
        {...getRootProps()}
        role="button"
        aria-label="Upload statement file"
        className={`flex cursor-pointer flex-col items-center justify-center rounded-none border-2 border-dashed p-10 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
          isDragActive
            ? "border-primary bg-primary/5"
            : "border-border bg-secondary/20 hover:border-muted-foreground/40"
        }`}
      >
        <input
          {...getInputProps({ "aria-label": "Statement file to upload" })}
        />
        {uploading ? (
          <div className="flex flex-col items-center gap-2">
            <div className="h-8 w-8 animate-spin rounded-none border-2 border-border border-t-primary" />
            <span className="text-sm text-muted-foreground">Processing...</span>
          </div>
        ) : (
          <>
            <Upload className="mb-3 h-10 w-10 text-muted-foreground" />
            <p className="text-sm font-medium text-foreground">
              Drop MT5 statement or CSV here
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              Supports .html, .htm, .csv, .tsv
            </p>
          </>
        )}
      </div>

      {result && (
        <div className="flex items-start gap-3 rounded-lg border border-profit/20 bg-profit/5 p-4">
          <CheckCircle className="mt-0.5 h-5 w-5 shrink-0 text-profit" />
          <div className="text-sm">
            <p className="font-medium text-profit">Upload successful</p>
            <div className="mt-1 space-y-0.5 text-muted-foreground">
              <p>
                <FileText className="mr-1 inline h-3.5 w-3.5" />
                {result.filename}
              </p>
              <p>{result.trade_count} trades parsed</p>
              {result.date_range && (
                <p>
                  {result.date_range[0]} to {result.date_range[1]}
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {rejectionError && (
        <div className="flex items-start gap-3 rounded-lg border border-loss/20 bg-loss/5 p-4">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-loss" />
          <div className="text-sm">
            <p className="font-medium text-loss">File rejected</p>
            <p className="mt-1 text-muted-foreground">{rejectionError}</p>
          </div>
        </div>
      )}

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-loss/20 bg-loss/5 p-4">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-loss" />
          <div className="text-sm">
            <p className="font-medium text-loss">Upload failed</p>
            <p className="mt-1 text-muted-foreground">{error}</p>
          </div>
        </div>
      )}
    </div>
  );
}
