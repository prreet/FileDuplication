import { startTransition, useDeferredValue, useEffect, useState } from "react";

import {
  clearStoredToken,
  deleteFile,
  downloadFile,
  fetchCurrentUser,
  fetchFiles,
  fetchStats,
  getStoredToken,
} from "./api";
import { AuthPanel } from "./components/AuthPanel";
import { FilesTable } from "./components/FilesTable";
import { FiltersBar } from "./components/FiltersBar";
import { StatCards } from "./components/StatCards";
import { UploadPanel } from "./components/UploadPanel";
import type { DashboardStats, FileRecord, FilterStatus, User } from "./types";

type BannerState = {
  kind: "success" | "error";
  text: string;
} | null;

const apiBaseUrl =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://localhost:8000/api";
const maxFileSizeMb = Number(import.meta.env.VITE_MAX_FILE_SIZE_MB ?? "10");

export default function App() {
  const [authToken, setAuthToken] = useState<string | null>(() => getStoredToken());
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(Boolean(getStoredToken()));
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [files, setFiles] = useState<FileRecord[]>([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<FilterStatus>("all");
  const [banner, setBanner] = useState<BannerState>(null);
  const [filesLoading, setFilesLoading] = useState(true);
  const [statsLoading, setStatsLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState(0);
  const deferredSearch = useDeferredValue(searchTerm);

  useEffect(() => {
    if (!authToken) {
      setAuthLoading(false);
      setCurrentUser(null);
      return;
    }
    const activeToken = authToken;

    let active = true;
    setAuthLoading(true);

    async function loadCurrentUser() {
      try {
        const response = await fetchCurrentUser(activeToken);
        if (active) {
          setCurrentUser(response.data);
        }
      } catch (error) {
        if (active) {
          clearStoredToken();
          setAuthToken(null);
          setCurrentUser(null);
          setBanner({
            kind: "error",
            text:
              error instanceof Error
                ? error.message
                : "Session expired. Please sign in again.",
          });
        }
      } finally {
        if (active) {
          setAuthLoading(false);
        }
      }
    }

    void loadCurrentUser();

    return () => {
      active = false;
    };
  }, [authToken]);

  useEffect(() => {
    if (!authToken || !currentUser) {
      setStats(null);
      setStatsLoading(false);
      return;
    }
    const activeToken = authToken;
    let active = true;

    async function loadStats() {
      setStatsLoading(true);
      try {
        const response = await fetchStats(activeToken);
        if (active) {
          setStats(response.data);
        }
      } catch (error) {
        if (active) {
          if (
            error instanceof Error &&
            error.message.toLowerCase().includes("sign in")
          ) {
            handleLogout();
            return;
          }
          setBanner({
            kind: "error",
            text:
              error instanceof Error
                ? error.message
                : "Unable to fetch dashboard statistics.",
          });
        }
      } finally {
        if (active) {
          setStatsLoading(false);
        }
      }
    }

    void loadStats();

    return () => {
      active = false;
    };
  }, [authToken, currentUser, refreshToken]);

  useEffect(() => {
    if (!authToken || !currentUser) {
      setFiles([]);
      setFilesLoading(false);
      return;
    }
    const activeToken = authToken;
    let active = true;

    async function loadFiles() {
      setFilesLoading(true);
      try {
        const response = await fetchFiles(deferredSearch, statusFilter, activeToken);
        if (active) {
          setFiles(response.data.items);
        }
      } catch (error) {
        if (active) {
          if (
            error instanceof Error &&
            error.message.toLowerCase().includes("sign in")
          ) {
            handleLogout();
            return;
          }
          setBanner({
            kind: "error",
            text:
              error instanceof Error
                ? error.message
                : "Unable to fetch uploaded files.",
          });
        }
      } finally {
        if (active) {
          setFilesLoading(false);
        }
      }
    }

    void loadFiles();

    return () => {
      active = false;
    };
  }, [authToken, currentUser, deferredSearch, statusFilter, refreshToken]);

  function triggerRefresh() {
    setRefreshToken((current) => current + 1);
  }

  function handleAuthenticated(token: string, user: User, message: string) {
    setAuthToken(token);
    setCurrentUser(user);
    setBanner({ kind: "success", text: message });
    triggerRefresh();
  }

  function handleLogout() {
    clearStoredToken();
    setAuthToken(null);
    setCurrentUser(null);
    setFiles([]);
    setStats(null);
    setSearchTerm("");
    setStatusFilter("all");
  }

  function handleUploadComplete(message: string) {
    setBanner({ kind: "success", text: message });
    triggerRefresh();
  }

  function handleUploadError(message: string) {
    setBanner({ kind: "error", text: message });
  }

  async function handleDelete(file: FileRecord) {
    const confirmed = window.confirm(
      `Delete "${file.original_filename}" from the metadata list?`,
    );
    if (!confirmed) {
      return;
    }

    setDeletingId(file.file_id);
    try {
      if (!authToken) {
        throw new Error("Please sign in again.");
      }
      const response = await deleteFile(file.file_id, authToken);
      setBanner({ kind: "success", text: response.message });
      triggerRefresh();
    } catch (error) {
      setBanner({
        kind: "error",
        text:
          error instanceof Error ? error.message : "Delete action failed.",
      });
    } finally {
      setDeletingId(null);
    }
  }

  async function handleDownload(file: FileRecord) {
    try {
      if (!authToken) {
        throw new Error("Please sign in again.");
      }
      await downloadFile(file.file_id, file.original_filename, authToken);
    } catch (error) {
      setBanner({
        kind: "error",
        text:
          error instanceof Error ? error.message : "Download failed.",
      });
    }
  }

  if (!authToken || !currentUser) {
    if (authLoading) {
      return (
        <main className="auth-shell">
          <section className="panel auth-panel">
            <h1>Checking your session...</h1>
          </section>
        </main>
      );
    }
    return <AuthPanel onAuthenticated={handleAuthenticated} />;
  }

  return (
    <main className="page-shell">
      <div className="hero">
        <div>
          <p className="eyebrow">Signed in as {currentUser.email}</p>
          <h1>Cloud Based Improved File Handling and Duplication Removal Using MD5</h1>
          <p className="hero-copy">
            Upload files, compute MD5 hashes, prevent duplicate storage, and
            manage the records from one small dashboard.
          </p>
        </div>
        <div className="panel hero-note user-card">
          <p className="muted-label">Account</p>
          <p>{currentUser.email}</p>
          <button className="table-button" type="button" onClick={handleLogout}>
            Log Out
          </button>
        </div>
      </div>

      {banner ? (
        <div className={`notice-banner ${banner.kind}`}>{banner.text}</div>
      ) : null}

      <StatCards stats={stats} loading={statsLoading} />

      <section className="workspace-grid">
        <UploadPanel
          token={authToken}
          onUploadComplete={handleUploadComplete}
          onUploadError={handleUploadError}
        />
        <FiltersBar
          searchTerm={searchTerm}
          statusFilter={statusFilter}
          onSearchChange={(value) =>
            startTransition(() => {
              setSearchTerm(value);
            })
          }
          onStatusChange={(value) => setStatusFilter(value)}
        />
      </section>

      <FilesTable
        files={files}
        loading={filesLoading}
        deletingId={deletingId}
        onDelete={handleDelete}
        onDownload={handleDownload}
      />

      <footer className="footer-panel panel">
        <div>
          <p className="muted-label">Status</p>
          <p>API base: {apiBaseUrl}</p>
        </div>
        <div>
          <p className="muted-label">Validation</p>
          <p>Maximum upload size: {maxFileSizeMb} MB</p>
        </div>
        <div>
          <p className="muted-label">Duplicate rule</p>
          <p>Matching MD5 hashes reuse the same stored object.</p>
        </div>
      </footer>
    </main>
  );
}
