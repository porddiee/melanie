"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ExternalLink,
  RotateCcw,
  Trash2,
  Upload,
} from "lucide-react";
import { DataTable, type DataTableColumn } from "@/components/common/DataTable";
import { TableSkeleton } from "@/components/common/Skeleton";
import { CsvImportDialog } from "@/components/datasets/CsvImportDialog";
import { Button } from "@/components/ui/button";
import { ApiClientError } from "@/lib/api-client";
import { datasetService } from "@/services/datasetService";
import {
  DATASET_CATEGORIES,
  type DatasetDetailResponse,
  type DatasetItem,
} from "@/types/datasets";

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<DatasetItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");
  const [importOpen, setImportOpen] = useState(false);

  const [selectedDetail, setSelectedDetail] =
    useState<DatasetDetailResponse | null>(null);

  const loadDatasets = useCallback(async (s: string, c: string) => {
    try {
      const res = await datasetService.list(s, c);
      setDatasets(res.items);
      setError(null);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load datasets."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    datasetService
      .list(search, category)
      .then((res) => {
        if (!active) return;
        setDatasets(res.items);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to load datasets."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [search, category]);

  const handleViewDetail = async (id: string) => {
    try {
      const detail = await datasetService.getDetail(id);
      setSelectedDetail(detail);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load dataset details."
      );
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await datasetService.deleteDataset(id);
      if (selectedDetail?.dataset.id === id) {
        setSelectedDetail(null);
      }
      await loadDatasets(search, category);
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to delete dataset."
      );
    }
  };

  const columns: DataTableColumn<DatasetItem>[] = [
    {
      key: "name",
      header: "Dataset Name",
      render: (row) => (
        <button
          type="button"
          onClick={() => void handleViewDetail(row.id)}
          className="text-left font-medium text-primary hover:underline"
        >
          {row.name}
        </button>
      ),
    },
    {
      key: "category",
      header: "Category",
      render: (row) => <span className="text-xs">{row.category}</span>,
    },
    {
      key: "coverage",
      header: "Coverage",
      render: (row) => <span className="text-xs">{row.coverage}</span>,
    },
    {
      key: "date_range",
      header: "Date Range",
      render: (row) => (
        <span className="font-mono text-xs text-muted-foreground">
          {row.date_range || "—"}
        </span>
      ),
    },
    {
      key: "source",
      header: "Source",
      render: (row) => (
        <div className="text-xs">
          <p className="text-foreground">{row.source}</p>
          <span
            className={
              row.is_demonstration
                ? "text-[11px] text-amber-700"
                : "text-[11px] text-primary"
            }
          >
            {row.is_demonstration ? "Demonstration" : "Official Data"}
          </span>
        </div>
      ),
    },
    {
      key: "updated_at",
      header: "Last Updated",
      render: (row) => (
        <span className="text-xs text-muted-foreground">
          {new Date(row.updated_at).toLocaleDateString()}
        </span>
      ),
    },
    {
      key: "status",
      header: "Status",
      align: "right",
      render: (row) => (
        <span className="rounded-md bg-secondary px-2 py-0.5 text-xs font-medium capitalize text-foreground">
          {row.status} ({row.record_count.toLocaleString()})
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Search & Category Filters */}
      <section className="rounded-xl border border-border bg-card p-4 shadow-xs">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="grid flex-1 gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor="dataset-search"
                className="mb-1 block text-xs font-medium text-muted-foreground"
              >
                Search Datasets
              </label>
              <input
                id="dataset-search"
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by name, source, or coverage..."
                className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="dataset-category"
                className="mb-1 block text-xs font-medium text-muted-foreground"
              >
                Category
              </label>
              <select
                id="dataset-category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none"
              >
                <option value="ALL">All Categories</option>
                {DATASET_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setSearch("");
                setCategory("ALL");
              }}
            >
              <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
              Reset
            </Button>
            <Button size="sm" onClick={() => setImportOpen(true)}>
              <Upload className="mr-1.5 h-3.5 w-3.5" />
              Upload CSV
            </Button>
          </div>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Dataset Catalog */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold tracking-tight text-foreground">
              Philippine Dataset Catalog
            </h2>
            <p className="text-xs text-muted-foreground">
              Click any dataset name to inspect provenance metadata and imported
              records.
            </p>
          </div>
          <span className="text-xs text-muted-foreground">
            {datasets.length} dataset(s)
          </span>
        </div>

        {loading ? (
          <TableSkeleton rows={6} />
        ) : (
          <DataTable
            columns={columns}
            data={datasets}
            getRowKey={(row) => row.id}
            emptyTitle="No datasets found"
            emptyDescription="Upload a validated CSV dataset or clear your search/category filters."
          />
        )}
      </section>

      {/* Provenance Detail Panel */}
      {selectedDetail && (
        <section className="rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-4">
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-semibold text-foreground">
                  {selectedDetail.dataset.name}
                </h3>
                <span className="rounded-md bg-secondary px-2 py-0.5 text-xs font-medium text-foreground">
                  {selectedDetail.dataset.is_demonstration
                    ? "Demonstration"
                    : "Official Data"}
                </span>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">
                {selectedDetail.dataset.description || "No description provided."}
              </p>
            </div>

            <div className="flex items-center gap-2">
              {selectedDetail.dataset.source_url && (
                <a
                  href={selectedDetail.dataset.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex h-8 items-center gap-1 rounded-md border border-border px-2.5 text-xs font-medium text-foreground hover:bg-muted"
                >
                  Source <ExternalLink className="h-3 w-3" />
                </a>
              )}
              {selectedDetail.dataset.file_format === "CSV" && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => void handleDelete(selectedDetail.dataset.id)}
                >
                  <Trash2 className="mr-1 h-3.5 w-3.5 text-destructive" />
                  Delete
                </Button>
              )}
            </div>
          </div>

          <dl className="mt-4 grid gap-3 text-xs sm:grid-cols-3">
            <div>
              <dt className="text-muted-foreground">Original Source</dt>
              <dd className="font-medium text-foreground">
                {selectedDetail.dataset.source}
              </dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Units of Measurement</dt>
              <dd className="font-medium text-foreground">
                {selectedDetail.dataset.units || "—"}
              </dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Imported Records</dt>
              <dd className="font-medium text-foreground">
                {selectedDetail.dataset.record_count.toLocaleString()}
              </dd>
            </div>
          </dl>

          {selectedDetail.records.length > 0 && (
            <div className="mt-4">
              <DataTable
                columns={[
                  {
                    key: "psgc",
                    header: "PSGC",
                    render: (r) => (
                      <span className="font-mono text-xs text-primary">
                        {r.psgc_code}
                      </span>
                    ),
                  },
                  {
                    key: "loc",
                    header: "Location",
                    render: (r) => r.location_name,
                  },
                  {
                    key: "ind",
                    header: "Indicator",
                    render: (r) => r.indicator_name,
                  },
                  { key: "yr", header: "Year", render: (r) => r.year },
                  {
                    key: "val",
                    header: "Value",
                    align: "right",
                    render: (r) =>
                      `${r.value.toLocaleString()} ${r.unit}`.trim(),
                  },
                ]}
                data={selectedDetail.records}
                getRowKey={(r) =>
                  `${r.psgc_code}-${r.indicator_name}-${r.year}`
                }
              />
            </div>
          )}
        </section>
      )}

      <CsvImportDialog
        open={importOpen}
        onClose={() => setImportOpen(false)}
        onImported={() => void loadDatasets(search, category)}
      />
    </div>
  );
}
