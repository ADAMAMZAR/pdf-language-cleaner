import { useEffect, useRef, useState, type DragEvent, type FormEvent } from "react";
import "./App.css";

type Languages = Record<string, string>;

type Status =
  | { kind: "idle" }
  | { kind: "processing" }
  | { kind: "error"; message: string }
  | { kind: "success"; url: string; filename: string };

function App() {
  const [languages, setLanguages] = useState<Languages>({});
  const [language, setLanguage] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [status, setStatus] = useState<Status>({ kind: "idle" });
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetch("/api/languages")
      .then((res) => res.json())
      .then(setLanguages)
      .catch(() => setStatus({ kind: "error", message: "Could not reach the server. Is it running?" }));
  }, []);

  function pickFile(candidate: File | undefined | null) {
    if (!candidate) return;
    if (!candidate.name.toLowerCase().endsWith(".pptx")) {
      setStatus({ kind: "error", message: "Only .pptx files are supported." });
      return;
    }
    setFile(candidate);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    pickFile(e.dataTransfer.files[0]);
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    if (!file) {
      setStatus({ kind: "error", message: "Choose a .pptx file first." });
      return;
    }
    if (!language) {
      setStatus({ kind: "error", message: "Choose a language to strike." });
      return;
    }

    setStatus({ kind: "processing" });

    const formData = new FormData();
    formData.append("file", file);
    formData.append("language", language);

    try {
      const res = await fetch("/api/process", { method: "POST", body: formData });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        setStatus({ kind: "error", message: data.detail || "Something went wrong while processing the file." });
        return;
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);

      const disposition = res.headers.get("Content-Disposition") || "";
      const match = disposition.match(/filename="?([^"]+)"?/);
      const filename = match ? match[1] : file.name.replace(/\.pptx$/i, "_cleaned.pptx");

      setStatus({ kind: "success", url, filename });
    } catch {
      setStatus({ kind: "error", message: "Could not reach the server. Is it running?" });
    }
  }

  const isProcessing = status.kind === "processing";

  return (
    <div className="desk">
      <div className="masthead">
        <span className="masthead__rule" />
        <h1 className="masthead__title">Strike / Out</h1>
        <span className="masthead__rule" />
      </div>
      <p className="masthead__subtitle">a desk for editing bilingual slide decks down to one language</p>

      <main className="sheet">
        <div className="sheet__pin" />
        <div className="stamp stamp--corner">
          Editor's
          <br />
          Copy
        </div>

        <form className="form" onSubmit={handleSubmit}>
          <div className="field">
            <label className="field__label" htmlFor="language">
              <span className="field__index">01</span> Strike this language
            </label>
            <div className="select-wrap">
              <select
                id="language"
                name="language"
                required
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
              >
                <option value="" disabled>
                  — choose a language —
                </option>
                {Object.entries(languages).map(([code, name]) => (
                  <option key={code} value={code}>
                    {name}
                  </option>
                ))}
              </select>
            </div>
            <p className="field__hint">
              Every line written in this language gets struck from the deck. English (and everything else) stays.
            </p>
          </div>

          <div className="field">
            <label className="field__label">
              <span className="field__index">02</span> Submit the manuscript
            </label>

            <div
              className={`dropzone ${dragging ? "dropzone--drag" : ""}`}
              onClick={() => fileInputRef.current?.click()}
              onDragEnter={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragOver={(e) => e.preventDefault()}
              onDragLeave={(e) => {
                e.preventDefault();
                setDragging(false);
              }}
              onDrop={handleDrop}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pptx"
                hidden
                onChange={(e) => pickFile(e.target.files?.[0])}
              />
              <div className="dropzone__hatching" aria-hidden="true" />
              <div className="dropzone__content">
                <svg className="dropzone__icon" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path
                    d="M32 6 L32 40 M20 26 L32 40 L44 26"
                    stroke="currentColor"
                    strokeWidth="3"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  <path
                    d="M10 46 V54 H54 V46"
                    stroke="currentColor"
                    strokeWidth="3"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                <p className="dropzone__text">
                  <strong>Drop a .pptx here</strong> or click to browse
                </p>
                <p className="dropzone__filename">{file?.name ?? ""}</p>
              </div>
            </div>
            <p className="field__hint">Max 50&nbsp;MB. Nothing is stored — your file is processed in memory and discarded.</p>
          </div>

          <button type="submit" className={`stamp-button ${isProcessing ? "is-stamping" : ""}`} disabled={isProcessing}>
            <span className="stamp-button__ring">
              <span className="stamp-button__label">Strike &amp; Return</span>
            </span>
          </button>
        </form>

        <div className="status">
          {status.kind === "processing" && (
            <div className="status__row">
              <p className="status__message processing-text">Striking selected language from the manuscript</p>
            </div>
          )}
          {status.kind === "error" && (
            <div className="status__row">
              <p className="status__message status__message--error">{status.message}</p>
            </div>
          )}
          {status.kind === "success" && (
            <div className="status__row">
              <span className="status__cleared">
                <span className="status__cleared-stamp">Cleared</span>
              </span>
              <a className="download-link" href={status.url} download={status.filename}>
                Download cleaned file
              </a>
            </div>
          )}
        </div>
      </main>

      <footer className="footnote">
        <span>Local processing · no database · regex-driven</span>
      </footer>
    </div>
  );
}

export default App;
