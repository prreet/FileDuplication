import type { DashboardStats } from "../types";

interface StatCardsProps {
  stats: DashboardStats | null;
  loading: boolean;
}

function formatBytes(value: number): string {
  if (value === 0) {
    return "0 B";
  }

  const units = ["B", "KB", "MB", "GB"];
  const unitIndex = Math.min(
    Math.floor(Math.log(value) / Math.log(1024)),
    units.length - 1,
  );
  const normalized = value / 1024 ** unitIndex;
  return `${normalized.toFixed(unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
}

export function StatCards({ stats, loading }: StatCardsProps) {
  const items = [
    {
      label: "Total uploads",
      value: stats?.total_files_uploaded ?? 0,
      helper: "Every upload attempt",
    },
    {
      label: "Unique files",
      value: stats?.unique_files_stored ?? 0,
      helper: "Distinct MD5 hashes stored",
    },
    {
      label: "Duplicates prevented",
      value: stats?.duplicates_prevented ?? 0,
      helper: "Re-uploaded files blocked",
    },
    {
      label: "Storage saved",
      value: formatBytes(stats?.total_storage_saved_bytes ?? 0),
      helper: "Bytes not stored twice",
    },
  ];

  return (
    <section className="stats-grid">
      {items.map((item) => (
        <article className="panel stat-card" key={item.label}>
          <p className="muted-label">{item.label}</p>
          <h2>{loading ? "..." : item.value}</h2>
          <p className="muted-copy">{item.helper}</p>
        </article>
      ))}
    </section>
  );
}

