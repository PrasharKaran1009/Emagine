import React from "react";
import { useTheme } from "../theme/themeContextValue";

function ProcessingHistory({ result, selectedStep, onStepClick }) {
  const { theme, isDark } = useTheme();

  const stepOrder = ["1_denoise", "2_upscale", "3_clahe", "4_color", "5_sharpen", "6_final"];

  const metadata = {
    "1_denoise": {
      title: "Adaptive Denoise",
      desc: "Variance-tuned noise filtering",
      badge: "DIP",
    },
    "2_upscale": {
      title: "Super-Resolution",
      desc: "Super-Light DIP / AI Upscale",
      badge: "SCALE",
    },
    "3_clahe": {
      title: "CLAHE Equalization",
      desc: "Local luminance contrast",
      badge: "TONE",
    },
    "4_color": {
      title: "Color Grading",
      desc: "Dynamic saturation boost",
      badge: "COLOR",
    },
    "5_sharpen": {
      title: "Detail Sharpening",
      desc: "High-pass unsharp mask",
      badge: "KERNEL",
    },
    "6_final": {
      title: "Final Master",
      desc: "High-fidelity reconstructed image",
      badge: "MASTER",
    },
  };

  if (!result || !result.steps) {
    return (
      <div style={{
        ...styles.emptyContainer,
        background: isDark ? "rgba(14, 15, 20, 0.6)" : "rgba(255, 255, 255, 0.6)",
        borderLeft: `1px solid ${theme.colors.border}`,
      }}>
        <div style={styles.emptyContent}>
          <div style={styles.emptyIcon}>
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ color: theme.colors.muted }}>
              <circle cx="12" cy="12" r="10"></circle>
              <polyline points="12 6 12 12 16 14"></polyline>
            </svg>
          </div>
          <p style={{ color: theme.colors.text, fontSize: "14px", fontWeight: "700" }}>Pipeline Idle</p>
          <p style={{ color: theme.colors.muted, fontSize: "12px", marginTop: "4px" }}>
            Upload an image to observe each stage of enhancement in real-time.
          </p>
        </div>
      </div>
    );
  }

  const completedCount = stepOrder.filter((k) => result.steps[k]).length;
  const isDone = completedCount >= stepOrder.length;

  return (
    <div style={{
      ...styles.container,
      background: isDark ? "rgba(14, 15, 20, 0.75)" : "rgba(255, 255, 255, 0.8)",
      borderLeft: `1px solid ${theme.colors.border}`,
      backdropFilter: "blur(16px)",
    }}>
      {/* Header with Progress Bar */}
      <div style={styles.header}>
        <div style={styles.headerTop}>
          <h3 style={{ ...styles.heading, color: theme.colors.text }}>
            Processing Timeline
          </h3>
          <span style={{
            ...styles.counterBadge,
            background: isDone ? "rgba(16, 185, 129, 0.15)" : "rgba(56, 189, 248, 0.15)",
            color: isDone ? "#34d399" : "#38bdf8",
            border: `1px solid ${isDone ? "rgba(16, 185, 129, 0.3)" : "rgba(56, 189, 248, 0.3)"}`,
          }}>
            {completedCount} / {stepOrder.length} Stages
          </span>
        </div>

        {/* Mini progress bar */}
        <div style={styles.progressBarTrack}>
          <div style={{
            ...styles.progressBarFill,
            width: `${(completedCount / stepOrder.length) * 100}%`,
            background: isDone
              ? "linear-gradient(90deg, #10b981 0%, #34d399 100%)"
              : "linear-gradient(90deg, #38bdf8 0%, #6366f1 100%)",
          }} />
        </div>
      </div>

      {/* Step Stack */}
      <div style={styles.stack}>
        {stepOrder.map((key, idx) => {
          const stepData = metadata[key] || { title: key, desc: "", badge: "STEP" };
          const hasImage = Boolean(result.steps[key]);
          const isActive = selectedStep === key;

          if (!hasImage) {
            return (
              <div key={key} style={styles.pendingCard}>
                <div style={styles.pendingIndex}>{idx + 1}</div>
                <div style={styles.cardInfo}>
                  <span style={{ ...styles.stepName, color: theme.colors.muted }}>
                    {stepData.title}
                  </span>
                  <span style={{ fontSize: "11px", color: isDark ? "#4b5563" : "#9ca3af" }}>
                    Queued in pipeline...
                  </span>
                </div>
              </div>
            );
          }

          return (
            <div
              key={key}
              className="hover-scale-subtle"
              onClick={() => onStepClick(isActive ? null : key)}
              style={{
                ...styles.historyCard,
                background: isActive
                  ? (isDark ? "rgba(56, 189, 248, 0.12)" : "rgba(56, 189, 248, 0.1)")
                  : (isDark ? "rgba(255, 255, 255, 0.03)" : "rgba(0, 0, 0, 0.02)"),
                border: `1px solid ${isActive ? "#38bdf8" : theme.colors.border}`,
                boxShadow: isActive ? "0 0 20px rgba(56, 189, 248, 0.25)" : "none",
              }}
            >
              <div style={styles.cardLeft}>
                <div style={{
                  ...styles.stepNumber,
                  background: isActive ? "#38bdf8" : (isDark ? "#262626" : "#e5e7eb"),
                  color: isActive ? "#0f172a" : theme.colors.text,
                }}>
                  {idx + 1}
                </div>

                <div style={styles.cardInfo}>
                  <div style={styles.titleRow}>
                    <span style={{
                      ...styles.stepName,
                      color: isActive ? "#38bdf8" : theme.colors.text,
                    }}>
                      {stepData.title}
                    </span>
                    <span style={styles.stageTag}>{stepData.badge}</span>
                  </div>
                  <span style={styles.stepDesc}>{stepData.desc}</span>
                </div>
              </div>

              <div style={styles.thumbWrapper}>
                <img
                  src={result.steps[key]}
                  alt={key}
                  style={{
                    ...styles.thumb,
                    border: `1px solid ${isActive ? "#38bdf8" : theme.colors.border}`,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

const styles = {
  container: {
    width: "100%",
    height: "100%",
    padding: "24px 20px",
    overflowY: "auto",
    display: "flex",
    flexDirection: "column",
  },
  emptyContainer: {
    width: "100%",
    height: "100%",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: "32px",
    textAlign: "center",
  },
  emptyContent: {
    maxWidth: "240px",
  },
  emptyIcon: {
    width: "48px",
    height: "48px",
    borderRadius: "14px",
    background: "rgba(255, 255, 255, 0.05)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    margin: "0 auto 16px auto",
  },
  header: {
    marginBottom: "20px",
    paddingBottom: "14px",
    borderBottom: "1px solid rgba(255, 255, 255, 0.08)",
  },
  headerTop: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "10px",
  },
  heading: {
    fontSize: "12px",
    fontWeight: "800",
    textTransform: "uppercase",
    letterSpacing: "1px",
  },
  counterBadge: {
    fontSize: "11px",
    fontWeight: "700",
    padding: "3px 10px",
    borderRadius: "12px",
  },
  progressBarTrack: {
    width: "100%",
    height: "4px",
    borderRadius: "2px",
    background: "rgba(255, 255, 255, 0.08)",
    overflow: "hidden",
  },
  progressBarFill: {
    height: "100%",
    borderRadius: "2px",
    transition: "width 0.4s ease",
  },
  stack: {
    display: "flex",
    flexDirection: "column",
    gap: "10px",
  },
  historyCard: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "12px 14px",
    borderRadius: "14px",
    cursor: "pointer",
    transition: "all 0.2s cubic-bezier(0.16, 1, 0.3, 1)",
  },
  pendingCard: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
    padding: "12px 14px",
    borderRadius: "14px",
    opacity: 0.4,
    border: "1px dashed rgba(255, 255, 255, 0.1)",
  },
  pendingIndex: {
    width: "24px",
    height: "24px",
    borderRadius: "8px",
    background: "rgba(255, 255, 255, 0.05)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: "11px",
    fontWeight: "700",
    color: "#6b7280",
  },
  cardLeft: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
    flex: 1,
  },
  stepNumber: {
    width: "24px",
    height: "24px",
    borderRadius: "8px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: "11px",
    fontWeight: "800",
    flexShrink: 0,
  },
  cardInfo: {
    display: "flex",
    flexDirection: "column",
    gap: "2px",
    overflow: "hidden",
  },
  titleRow: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
  stepName: {
    fontSize: "13px",
    fontWeight: "700",
    whiteSpace: "nowrap",
  },
  stageTag: {
    fontSize: "9px",
    fontWeight: "800",
    padding: "1px 6px",
    borderRadius: "4px",
    background: "rgba(255, 255, 255, 0.08)",
    color: "#9ca3af",
    letterSpacing: "0.5px",
  },
  stepDesc: {
    fontSize: "11px",
    color: "#9ca3af",
  },
  thumbWrapper: {
    width: "48px",
    height: "48px",
    borderRadius: "8px",
    overflow: "hidden",
    flexShrink: 0,
    marginLeft: "10px",
  },
  thumb: {
    width: "100%",
    height: "100%",
    objectFit: "cover",
    display: "block",
  },
};

export default ProcessingHistory;
