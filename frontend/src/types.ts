export type UploadStatus = "unique" | "duplicate";
export type FilterStatus = "all" | UploadStatus;

export interface User {
  user_id: string;
  email: string;
  created_at: string;
}

export interface FileRecord {
  file_id: string;
  owner_user_id: string | null;
  owner_email: string | null;
  original_filename: string;
  file_size: number;
  mime_type: string;
  md5_hash: string;
  s3_key: string;
  upload_time: string;
  upload_status: UploadStatus;
  duplicate_of: string | null;
}

export interface UploadResult {
  file: FileRecord;
  duplicate_detected: boolean;
  existing_file: FileRecord | null;
}

export interface DashboardStats {
  total_files_uploaded: number;
  unique_files_stored: number;
  duplicates_prevented: number;
  total_storage_saved_bytes: number;
}

export interface ApiMessage {
  success: boolean;
  message: string;
}

export interface AuthResponse extends ApiMessage {
  data: {
    access_token: string;
    token_type: string;
    user: User;
  };
}

export interface CurrentUserResponse {
  success: boolean;
  data: User;
}

export interface UploadResponse extends ApiMessage {
  data: UploadResult;
}

export interface FilesResponse {
  success: boolean;
  data: {
    items: FileRecord[];
    total: number;
  };
}

export interface FileResponse {
  success: boolean;
  data: FileRecord;
}

export interface StatsResponse {
  success: boolean;
  data: DashboardStats;
}

export interface DeleteResponse extends ApiMessage {
  data: {
    file_id: string;
    storage_deleted: boolean;
  };
}
