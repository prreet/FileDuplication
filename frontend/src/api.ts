import type {
  AuthResponse,
  CurrentUserResponse,
  DeleteResponse,
  FilesResponse,
  FilterStatus,
  StatsResponse,
  UploadResponse,
} from "./types";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://localhost:8000/api";
const TOKEN_STORAGE_KEY = "ccsmini_auth_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function storeToken(token: string): void {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken(): void {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

async function request<T>(
  path: string,
  init?: RequestInit,
  token?: string | null,
): Promise<T> {
  const headers = new Headers(init?.headers);
  const activeToken = token ?? getStoredToken();
  if (activeToken) {
    headers.set("Authorization", `Bearer ${activeToken}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });
  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401) {
      clearStoredToken();
    }
    throw new Error(payload?.message || "Request failed. Please try again.");
  }

  return payload as T;
}

export async function signUp(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>("/auth/signup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export async function signIn(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>("/auth/signin", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export async function fetchCurrentUser(token: string): Promise<CurrentUserResponse> {
  return request<CurrentUserResponse>("/auth/me", undefined, token);
}

export async function fetchStats(token: string): Promise<StatsResponse> {
  return request<StatsResponse>("/stats", undefined, token);
}

export async function fetchFiles(
  search: string,
  status: FilterStatus,
  token: string,
): Promise<FilesResponse> {
  const params = new URLSearchParams();
  if (search.trim()) {
    params.set("search", search.trim());
  }
  if (status !== "all") {
    params.set("status", status);
  }

  const query = params.toString();
  return request<FilesResponse>(`/files${query ? `?${query}` : ""}`, undefined, token);
}

export async function uploadFile(file: File, token: string): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return request<UploadResponse>("/upload", {
    method: "POST",
    body: formData,
  }, token);
}

export async function deleteFile(fileId: string, token: string): Promise<DeleteResponse> {
  return request<DeleteResponse>(`/files/${fileId}`, {
    method: "DELETE",
  }, token);
}

export async function downloadFile(
  fileId: string,
  filename: string,
  token: string,
): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/download/${fileId}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    if (response.status === 401) {
      clearStoredToken();
    }
    throw new Error(payload?.message || "Download failed. Please try again.");
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
