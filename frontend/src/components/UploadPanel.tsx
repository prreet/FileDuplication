import { useRef, useState } from "react";
import type { FormEvent } from "react";

import { uploadFile } from "../api";

interface UploadPanelProps {
  token: string;
  onUploadComplete: (message: string) => void;
  onUploadError: (message: string) => void;
}

const maxFileSizeMb = Number(import.meta.env.VITE_MAX_FILE_SIZE_MB ?? "10");

export function UploadPanel({
  token,
  onUploadComplete,
  onUploadError,
}: UploadPanelProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [inlineMessage, setInlineMessage] = useState<string>("");
  const [inlineError, setInlineError] = useState<string>("");
  const [isUploading, setIsUploading] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedFile) {
      const message = "Please choose a file before uploading.";
      setInlineError(message);
      setInlineMessage("");
      onUploadError(message);
      return;
    }
    if (selectedFile.size > maxFileSizeMb * 1024 * 1024) {
      const message = `File exceeds the ${maxFileSizeMb} MB size limit.`;
      setInlineError(message);
      setInlineMessage("");
      onUploadError(message);
      return;
    }

    setIsUploading(true);
    setInlineError("");
    setInlineMessage("");

    try {
      const response = await uploadFile(selectedFile, token);
      setInlineMessage(response.message);
      onUploadComplete(response.message);
      setSelectedFile(null);
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Upload failed unexpectedly.";
      setInlineError(message);
      onUploadError(message);
    } finally {
      setIsUploading(false);
    }
  }

  return (
    <section className="panel upload-panel">
      <div className="section-heading">
        <div>
          <p className="muted-label">Upload File</p>
          <h3>Check MD5 and store once</h3>
        </div>
        <span className="pill">Max {maxFileSizeMb} MB</span>
      </div>

      <form className="upload-form" onSubmit={handleSubmit}>
        <label className="file-picker">
          <span>Select file</span>
          <input
            ref={inputRef}
            type="file"
            onChange={(event) => {
              const file = event.target.files?.[0] ?? null;
              setSelectedFile(file);
              setInlineError("");
              setInlineMessage("");
            }}
            disabled={isUploading}
          />
        </label>

        <div className="selected-file">
          {selectedFile ? (
            <>
              <strong>{selectedFile.name}</strong>
              <span>{(selectedFile.size / 1024).toFixed(1)} KB</span>
            </>
          ) : (
            <span>No file selected yet.</span>
          )}
        </div>

        <button className="primary-button" type="submit" disabled={isUploading}>
          {isUploading ? "Uploading..." : "Upload and Check"}
        </button>

        <p className="muted-copy">
          Duplicate files are logged in metadata but skipped from storage.
        </p>

        {inlineMessage ? <p className="notice success">{inlineMessage}</p> : null}
        {inlineError ? <p className="notice error">{inlineError}</p> : null}
      </form>
    </section>
  );
}
