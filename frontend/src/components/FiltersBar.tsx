import type { FilterStatus } from "../types";

interface FiltersBarProps {
  searchTerm: string;
  statusFilter: FilterStatus;
  onSearchChange: (value: string) => void;
  onStatusChange: (value: FilterStatus) => void;
}

export function FiltersBar({
  searchTerm,
  statusFilter,
  onSearchChange,
  onStatusChange,
}: FiltersBarProps) {
  return (
    <section className="panel filters-panel">
      <div className="section-heading">
        <div>
          <p className="muted-label">Search and Filter</p>
          <h3>Find files by name or hash</h3>
        </div>
      </div>

      <div className="controls-grid">
        <label className="field">
          <span>Search</span>
          <input
            type="search"
            placeholder="Filename or MD5 hash"
            value={searchTerm}
            onChange={(event) => onSearchChange(event.target.value)}
          />
        </label>

        <label className="field">
          <span>Status</span>
          <select
            value={statusFilter}
            onChange={(event) => onStatusChange(event.target.value as FilterStatus)}
          >
            <option value="all">All files</option>
            <option value="unique">Unique only</option>
            <option value="duplicate">Duplicates only</option>
          </select>
        </label>
      </div>
    </section>
  );
}

