import type { FileRecord } from "../types";

interface FilesTableProps {
  files: FileRecord[];
  loading: boolean;
  deletingId: string | null;
  onDelete: (file: FileRecord) => void;
  onDownload: (file: FileRecord) => void;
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

function formatDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function FilesTable({
  files,
  loading,
  deletingId,
  onDelete,
  onDownload,
}: FilesTableProps) {
  return (
    <section className="panel table-panel">
      <div className="section-heading">
        <div>
          <p className="muted-label">Files Table</p>
          <h3>Stored files and duplicate history</h3>
        </div>
        <span className="pill">{files.length} rows</span>
      </div>

      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>Filename</th>
              <th>Status</th>
              <th>Size</th>
              <th>MIME type</th>
              <th>MD5 hash</th>
              <th>Uploaded</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} className="empty-state">
                  Loading files...
                </td>
              </tr>
            ) : files.length === 0 ? (
              <tr>
                <td colSpan={7} className="empty-state">
                  No files match the current search or filter.
                </td>
              </tr>
            ) : (
              files.map((file) => (
                <tr key={file.file_id}>
                  <td>
                    <div className="cell-stack">
                      <strong>{file.original_filename}</strong>
                      <span>{file.file_id}</span>
                    </div>
                  </td>
                  <td>
                    <span className={`status-badge ${file.upload_status}`}>
                      {file.upload_status}
                    </span>
                  </td>
                  <td>{formatBytes(file.file_size)}</td>
                  <td>{file.mime_type}</td>
                  <td className="hash-cell">{file.md5_hash}</td>
                  <td>{formatDate(file.upload_time)}</td>
                  <td>
                    <div className="action-row">
                      <button
                        className="table-button"
                        type="button"
                        onClick={() => onDownload(file)}
                      >
                        Download
                      </button>
                      <button
                        className="table-button danger"
                        type="button"
                        onClick={() => onDelete(file)}
                        disabled={deletingId === file.file_id}
                      >
                        {deletingId === file.file_id ? "Deleting..." : "Delete"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
