import { useState } from "react";
import { useTheme } from "../theme/ThemeContext";
import { API_ENDPOINTS } from "../api/apiConfig";

function UploadBox({ setImage, setProcessing, setResult, onUpload }) {
  const [dragging, setDragging] = useState(false);
  const { theme, isDark } = useTheme();

  const handleFile = async (file) => {
    if (!file) return;

    const url = URL.createObjectURL(file);

    if (setImage) setImage(url);
    if (setResult) setResult(null);
    if (setProcessing) setProcessing(true);

    if (onUpload) {
      await onUpload(file, url);
      if (setProcessing) setProcessing(false);
      return;
    }

    try {
      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch(API_ENDPOINTS.PROCESS_STREAM, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) throw new Error("Failed to process image");

      const reader = res.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let done = false;

      let streamedResult = { steps: {} };
      setResult(streamedResult);

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        if (value) {
          const chunk = decoder.decode(value, { stream: true });
          const parts = chunk.split("\n").filter((p) => p.trim());
          for (let p of parts) {
            try {
              const data = json_safe_parse(p);
              if (data && data.step && data.url) {
                streamedResult.steps[data.step] = data.url;

                if (data.step === "5_final" || data.step === "6_final") {
                  streamedResult.final = data.url;
                }

                setResult({ ...streamedResult, steps: { ...streamedResult.steps } });
              }
            } catch (err) {
              console.error("Parse error chunk:", err);
            }
          }
        }
      }
    } catch (err) {
      console.error("Upload failed:", err);
    } finally {
      setProcessing(false);
    }
  };

  const json_safe_parse = (str) => {
    try {
      return JSON.parse(str);
    } catch {
      return null;
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  // Helper to load sample image for quick testing
  const loadSample = async () => {
    // Generate a quick colored 200x200 canvas sample
    const canvas = document.createElement("canvas");
    canvas.width = 300;
    canvas.height = 300;
    const ctx = canvas.getContext("2d");
    // Gradient background
    const grad = ctx.createLinearGradient(0, 0, 300, 300);
    grad.addColorStop(0, "#0f172a");
    grad.addColorStop(1, "#1e1b4b");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 300, 300);

    // Text & shapes
    ctx.fillStyle = "#38bdf8";
    ctx.font = "bold 24px sans-serif";
    ctx.fillText("EMAGINE", 40, 140);
    ctx.fillStyle = "#94a3b8";
    ctx.font = "14px sans-serif";
    ctx.fillText("Sample AI Image Target", 40, 170);

    // Add noise simulation
    for (let i = 0; i < 500; i++) {
      ctx.fillStyle = `rgba(255, 255, 255, ${Math.random() * 0.15})`;
      ctx.fillRect(Math.random() * 300, Math.random() * 300, 2, 2);
    }

    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], "sample_test.png", { type: "image/png" });
        handleFile(file);
      }
    }, "image/png");
  };

  return (
    <div style={styles.container}>
      <div
        style={{
          ...styles.box,
          background: isDark ? "rgba(14, 15, 20, 0.65)" : "rgba(255, 255, 255, 0.8)",
          borderColor: dragging ? "#38bdf8" : theme.colors.border,
          boxShadow: dragging ? "0 0 40px rgba(56, 189, 248, 0.3)" : theme.glow,
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <input
          type="file"
          id="fileInput"
          accept="image/*"
          style={{ display: "none" }}
          onChange={(e) => {
            if (e.target.files && e.target.files[0]) {
              handleFile(e.target.files[0]);
            }
          }}
        />

        <div style={styles.content}>
          <div style={styles.uploadIconBadge}>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ color: "#38bdf8" }}>
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
          </div>

          <label htmlFor="fileInput" style={styles.titleText}>
            Drag & Drop image here, or <span style={styles.browseLink}>Browse Files</span>
          </label>

          <p style={{ color: theme.colors.muted, fontSize: "12px", marginTop: "4px" }}>
            Supports PNG, JPEG, WEBP • Automatic Neural Upscaling & Denoise
          </p>

          <div style={styles.quickActionRow}>
            <button
              type="button"
              onClick={loadSample}
              style={{
                ...styles.sampleBtn,
                background: isDark ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.05)",
                color: theme.colors.text,
                border: `1px solid ${theme.colors.border}`,
              }}
              className="hover-scale-subtle"
            >
              <span>⚡ Try Sample Benchmark Image</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

const styles = {
  container: {
    width: "100%",
    maxWidth: "760px",
    display: "flex",
    flexDirection: "column",
    gap: "16px",
  },
  box: {
    border: "2px dashed",
    borderRadius: "20px",
    padding: "48px 24px",
    textAlign: "center",
    cursor: "pointer",
    transition: "all 0.25s cubic-bezier(0.16, 1, 0.3, 1)",
    backdropFilter: "blur(16px)",
  },
  content: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
  },
  uploadIconBadge: {
    width: "56px",
    height: "56px",
    borderRadius: "16px",
    background: "linear-gradient(135deg, rgba(56, 189, 248, 0.15) 0%, rgba(99, 102, 241, 0.15) 100%)",
    border: "1px solid rgba(56, 189, 248, 0.3)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    marginBottom: "16px",
    boxShadow: "0 4px 20px rgba(56, 189, 248, 0.2)",
  },
  titleText: {
    fontSize: "16px",
    fontWeight: "700",
    cursor: "pointer",
    display: "block",
  },
  browseLink: {
    color: "#38bdf8",
    textDecoration: "underline",
    textUnderlineOffset: "3px",
  },
  quickActionRow: {
    marginTop: "20px",
    display: "flex",
    gap: "8px",
  },
  sampleBtn: {
    padding: "8px 16px",
    borderRadius: "12px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    gap: "6px",
    transition: "all 0.2s",
  },
};

export default UploadBox;
