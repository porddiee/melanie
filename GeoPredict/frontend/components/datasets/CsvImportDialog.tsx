"use client";

import { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Upload,
  X,
} from "lucide-react";
import { DataTable, type DataTableColumn } from "@/components/common/DataTable";
import { Button } from "@/components/ui/button";
import { ApiClientError } from "@/lib/api-client";
import { datasetService } from "@/services/datasetService";
import {
  DATASET_CATEGORIES,
  type DatasetPreviewResponse,
  type DatasetRecordItem,
} from "@/types/datasets";

interface CsvImportDialogProps {
  open: boolean;
  onClose: () => void;
  onImported: () => void;
}

const PREVIEW_COLUMNS: DataTableColumn<DatasetRecordItem>[] = [
  {
    key: "psgc_code",
    header: "PSGC",
    render: (r) => <span className="font-mono text-xs text-primary">{r.psgc_code}</span>,
  },
  { key: "location_name", header: "Location", render: (r) => r.location_name },
  { key: "indicator_name", header: "Indicator", render: (r) => r.indicator_name },
  { key: "year", header: "Year", render: (r) => r.year },
  {
    key: "value",
    header: "Value",
    align: "right",
    render: (r) => (
      <span className="font-mono text-xs">
        {r.value.toLocaleString()} {r.unit}
      </span>
    ),
  },
];

const SOURCE_PRESETS = [
  "Philippine Statistics Authority (PSA)",
  "Philippine Open Data",
  "World Bank Open Data",
  "PAGASA",
];

export function CsvImportDialog({
  open,
  onClose,
  onImported,
}: CsvImportDialogProps) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<DatasetPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [category, setCategory] = useState<string>(DATASET_CATEGORIES[0]);
  const [source, setSource] = useState<string>(SOURCE_PRESETS[0]);
  const [sourceUrl, setSourceUrl] = useState("");
  const [coverage, setCoverage] = useState("National (18 Regions)");
  const [dateRange, setDateRange] = useState("");
  const [units, setUnits] = useState("");
  const [description, setDescription] = useState("");
  const [isDemonstration, setIsDemonstration] = useState(false);

  if (!open) return null;

  const handleDownloadTemplate = () => {
    const template =
      "psgc_code,indicator_name,year,value,unit\n" +
      "1300000000,Population,2020,13484462,persons\n" +
      "1800000000,Population,2020,4760849,persons\n";
    const blob = new Blob([template], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "geopredict_dataset_template.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handlePreview = async () => {
    if (!file) return;
    setPreviewLoading(true);
    setError(null);
    try {
      const result = await datasetService.previewCsv(file);
      setPreview(result);
      if (result.detected_date_range && !dateRange) {
        setDateRange(result.detected_date_range);
      }
      if (!name) {
        setName(file.name.replace(/\.csv$/i, ""));
      }
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to preview CSV."
      );
      setPreview(null);
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleConfirmImport = async () => {
    if (!file || !preview?.valid) return;
    setImporting(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("name", name.trim());
      formData.append("category", category);
      formData.append("source", source.trim());
      formData.append("source_url", sourceUrl.trim());
      formData.append("coverage", coverage.trim());
      formData.append("date_range", dateRange.trim());
      formData.append("units", units.trim());
      formData.append("description", description.trim());
      formData.append("is_demonstration", String(isDemonstration));

      await datasetService.importCsv(formData);
      onImported();
      onClose();
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Dataset import failed."
      );
    } finally {
      setImporting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Import CSV Dataset"
      className="fixed inset-0 z-50 flex items-center justify-center bg-foreground/40 p-4 backdrop-blur-[1px]"
    >
      <div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-xl border border-border bg-card p-6 text-card-foreground shadow-lg">
        <div className="flex items-start justify-between gap-4 border-b border-border pb-4">
          <div>
            <h2 className="text-lg font-semibold text-foreground">
              Import Philippine Dataset (CSV)
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              Upload a CSV with <code>psgc_code</code>, <code>indicator_name</code>,{" "}
              <code>year</code>, and <code>value</code>. All rows are validated
              against the official PSGC masterlist before import.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close import dialog"
            className="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-5 space-y-5">
          {/* File selection & template */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-dashed border-border bg-muted/40 p-4">
            <div className="flex items-center gap-3">
              <FileSpreadsheet className="h-5 w-5 text-primary" />
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setFile(e.target.files?.[0] ?? null);
                  setPreview(null);
                  setError(null);
                }}
                className="text-xs text-foreground file:mr-3 file:rounded-md file:border file:border-border file:bg-card file:px-3 file:py-1.5 file:text-xs file:font-medium"
              />
            </div>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleDownloadTemplate}
              >
                <Download className="mr-1.5 h-3.5 w-3.5" />
                Template
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={!file || previewLoading}
                onClick={() => void handlePreview()}
              >
                {previewLoading ? "Validating..." : "Preview & Validate"}
              </Button>
            </div>
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-xs text-destructive">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Validation & Preview */}
          {preview && (
            <div className="space-y-3">
              {preview.valid ? (
                <div className="flex items-center gap-2 rounded-lg border border-emerald-600/30 bg-emerald-600/5 p-3 text-xs text-emerald-700">
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  <span>
                    Validation passed: <strong>{preview.valid_rows}</strong>{" "}
                    valid rows ({preview.detected_date_range || "N/A"}).
                  </span>
                </div>
              ) : (
                <div className="space-y-2 rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-xs text-destructive">
                  <p className="font-semibold">
                    Validation failed ({preview.errors.length} issue(s)). Import
                    is blocked until fixed:
                  </p>
                  <ul className="max-h-32 list-disc space-y-1 overflow-y-auto pl-4">
                    {preview.errors.map((err, i) => (
                      <li key={`${err.code}-${i}`}>{err.message}</li>
                    ))}
                  </ul>
                </div>
              )}

              {preview.preview_rows.length > 0 && (
                <DataTable
                  columns={PREVIEW_COLUMNS}
                  data={preview.preview_rows}
                  getRowKey={(r) => `${r.psgc_code}-${r.indicator_name}-${r.year}`}
                />
              )}
            </div>
          )}

          {/* Provenance Metadata */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Dataset Name *
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. PSA 2020 Regional Population"
                className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Category *
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
              >
                {DATASET_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Original Source *
              </label>
              <input
                type="text"
                list="source-presets"
                value={source}
                onChange={(e) => setSource(e.target.value)}
                className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
              />
              <datalist id="source-presets">
                {SOURCE_PRESETS.map((s) => (
                  <option key={s} value={s} />
                ))}
              </datalist>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Source URL
              </label>
              <input
                type="url"
                value={sourceUrl}
                onChange={(e) => setSourceUrl(e.target.value)}
                placeholder="https://psa.gov.ph/..."
                className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Geographic Coverage *
              </label>
              <input
                type="text"
                value={coverage}
                onChange={(e) => setCoverage(e.target.value)}
                className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-muted-foreground">
                  Date Range
                </label>
                <input
                  type="text"
                  value={dateRange}
                  onChange={(e) => setDateRange(e.target.value)}
                  placeholder="2020-2024"
                  className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-muted-foreground">
                  Units
                </label>
                <input
                  type="text"
                  value={units}
                  onChange={(e) => setUnits(e.target.value)}
                  placeholder="persons, mm, PHP"
                  className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm"
                />
              </div>
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                Description
              </label>
              <textarea
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Notes on methodology, scope, or caveats..."
                className="w-full rounded-md border border-input bg-card p-2.5 text-sm"
              />
            </div>

            <label className="flex items-center gap-2 text-xs text-foreground sm:col-span-2">
              <input
                type="checkbox"
                checked={isDemonstration}
                onChange={(e) => setIsDemonstration(e.target.checked)}
                className="h-4 w-4 rounded border-input"
              />
              Mark as demonstration dataset (unchecked = official government/institutional data)
            </label>
          </div>
        </div>

        <div className="mt-6 flex items-center justify-end gap-3 border-t border-border pt-4">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button
            disabled={!preview?.valid || !name.trim() || importing}
            onClick={() => void handleConfirmImport()}
          >
            <Upload className="mr-1.5 h-4 w-4" />
            {importing ? "Importing..." : "Confirm Import"}
          </Button>
        </div>
      </div>
    </div>
  );
}
