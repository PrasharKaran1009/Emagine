import { useState, useEffect, useCallback, useRef } from "react";
import { useTheme } from "../theme/ThemeContext";

function ImageSlider({ before, after, allSteps, activeStepKey, onClose, processing }) {
  const { theme, isDark } = useTheme();

  // View modes: 'split' (interactive wipe) | 'toggle' (A/B button) | 'side' (side-by-side)
  const [mode, setMode] = useState("split");
  const [toggleView, setToggleView] = useState("after");
  const [sliderPos, setSliderPos] = useState(50); // percentage 0 - 100
  const [downloadStep, setDownloadStep] = useState(activeStepKey || "6_final");
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const dropdownRef = useRef(null);

  // Zoom & Pan state
  const [scale, setScale] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDraggingCanvas, setIsDraggingCanvas] = useState(false);
  const [isDraggingSlider, setIsDraggingSlider] = useState(false);
  const dragStart = useRef({ x: 0, y: 0 });
  const containerRef = useRef(null);
  const cardRef = useRef(null);

  // Natural image dimensions for resolution badge
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });

  useEffect(() => {
    if (!after) return;
    const img = new Image();
    img.onload = () => {
      setDimensions({ width: img.naturalWidth, height: img.naturalHeight });
    };
    img.src = after;
  }, [after]);

  // Zoom via wheel
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const handleWheel = (e) => {
      e.preventDefault();
      setScale((prev) => {
        const next = Math.min(Math.max(1, prev - e.deltaY * 0.003), 6);
        if (next === 1) setPosition({ x: 0, y: 0 });
        return next;
      });
    };

    el.addEventListener("wheel", handleWheel, { passive: false });
    return () => el.removeEventListener("wheel", handleWheel);
  }, []);

  // Split-wipe slider dragging
  const handleSliderMove = useCallback((clientX) => {
    if (!cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    const x = clientX - rect.left;
    const pct = Math.max(0, Math.min(100, (x / rect.width) * 100));
    setSliderPos(pct);
  }, []);

  const handlePointerDown = (e) => {
    // If clicking slider handle or dividing line
    if (e.target.closest(".slider-handle") || e.target.closest(".slider-divider")) {
      setIsDraggingSlider(true);
      return;
    }
    // Canvas pan
    if (scale > 1) {
      setIsDraggingCanvas(true);
      dragStart.current = { x: e.clientX - position.x, y: e.clientY - position.y };
    }
  };

  const handlePointerMove = (e) => {
    if (isDraggingSlider) {
      handleSliderMove(e.clientX);
    } else if (isDraggingCanvas && scale > 1) {
      setPosition({
        x: e.clientX - dragStart.current.x,
        y: e.clientY - dragStart.current.y,
      });
    }
  };

  const handlePointerUp = () => {
    setIsDraggingSlider(false);
    setIsDraggingCanvas(false);
  };

  const handleResetZoom = () => {
    setScale(1);
    setPosition({ x: 0, y: 0 });
  };

  useEffect(() => {
    if (activeStepKey) setDownloadStep(activeStepKey);
  }, [activeStepKey]);

  useEffect(() => {
    function handleClickOutside(event) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsDropdownOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleDownload = useCallback(() => {
    const url = (allSteps && downloadStep && allSteps[downloadStep]) ? allSteps[downloadStep] : after;
    const stepName = downloadStep || "enhanced_image";

    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = img.naturalWidth;
      canvas.height = img.naturalHeight;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0);
      const link = document.createElement("a");
      link.download = `emagine_${stepName}.png`;
      link.href = canvas.toDataURL("image/png");
      link.click();
    };
    img.src = url;
  }, [after, allSteps, downloadStep]);

  if (!before || !after) {
    return (
      <div style={{ padding: "4rem 2rem", textAlign: "center", color: theme.colors.muted }}>
        <div className="pulse-dot" style={{ margin: "0 auto 12px auto" }} />
        <span>Synthesizing neural details...</span>
      </div>
    );
  }

  const pillBtn = (active) => ({
    padding: "6px 14px",
    borderRadius: "20px",
    fontSize: "12px",
    fontWeight: "600",
    border: "none",
    cursor: "pointer",
    transition: "all 0.2s ease",
    background: active ? (isDark ? "#ffffff" : theme.colors.text) : "transparent",
    color: active ? (isDark ? "#000000" : "#ffffff") : theme.colors.muted,
  });

  return (
    <div style={styles.wrapper}>
      {/* Top Floating Control Bar */}
      <div style={styles.topControlBar}>
        {/* View Mode Switcher */}
        <div style={{
          ...styles.pillGroup,
          background: isDark ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.05)",
          border: `1px solid ${theme.colors.borderSoft}`,
        }}>
          <button style={pillBtn(mode === "split")} onClick={() => setMode("split")}>
            Split Wipe
          </button>
          <button style={pillBtn(mode === "toggle")} onClick={() => setMode("toggle")}>
            A/B Toggle
          </button>
          <button style={pillBtn(mode === "side")} onClick={() => setMode("side")}>
            Side-by-Side
          </button>
        </div>

        {/* Resolution Badge & Zoom Controls */}
        <div style={styles.metaGroup}>
          {dimensions.width > 0 && (
            <div style={{
              ...styles.resBadge,
              background: isDark ? "rgba(56, 189, 248, 0.1)" : "rgba(56, 189, 248, 0.15)",
              color: isDark ? "#38bdf8" : "#0284c7",
              border: "1px solid rgba(56, 189, 248, 0.3)",
            }}>
              {dimensions.width} × {dimensions.height} px
            </div>
          )}

          <div style={{
            ...styles.pillGroup,
            background: isDark ? "rgba(255, 255, 255, 0.06)" : "rgba(0, 0, 0, 0.05)",
            border: `1px solid ${theme.colors.borderSoft}`,
          }}>
            <button
              style={styles.iconBtn}
              onClick={() => setScale((s) => Math.max(1, s - 0.5))}
              title="Zoom Out"
            >
              −
            </button>
            <span style={{ fontSize: "11px", fontWeight: "700", color: theme.colors.text, padding: "0 6px" }}>
              {Math.round(scale * 100)}%
            </span>
            <button
              style={styles.iconBtn}
              onClick={() => setScale((s) => Math.min(6, s + 0.5))}
              title="Zoom In"
            >
              +
            </button>
            {scale > 1 && (
              <button style={styles.iconBtn} onClick={handleResetZoom} title="Reset Zoom">
                ↺
              </button>
            )}
          </div>

          {!processing && onClose && (
            <button onClick={onClose} style={styles.closeBtn} title="Clear View">
              ✕
            </button>
          )}
        </div>
      </div>

      {/* Main Canvas Card */}
      <div
        ref={cardRef}
        style={{
          ...styles.card,
          background: isDark ? "rgba(14, 15, 20, 0.85)" : "rgba(255, 255, 255, 0.9)",
          border: `1px solid ${theme.colors.border}`,
          boxShadow: theme.glow,
        }}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
      >
        <div
          ref={containerRef}
          style={{
            ...styles.imageContainer,
            cursor: scale > 1 ? (isDraggingCanvas ? "grabbing" : "grab") : (mode === "split" ? "ew-resize" : "default"),
          }}
        >
          {/* Mode 1: Split Wipe Slider */}
          {mode === "split" && (
            <div style={{
              ...styles.canvasTransform,
              transform: `translate(${position.x}px, ${position.y}px) scale(${scale})`,
            }}>
              {/* After Image (Full background) */}
              <img src={after} alt="After" style={styles.baseImage} draggable={false} />

              {/* Before Image (Clipped overlay) */}
              <div style={{
                ...styles.clippedOverlay,
                clipPath: `polygon(0 0, ${sliderPos}% 0, ${sliderPos}% 100%, 0 100%)`,
              }}>
                <img src={before} alt="Before" style={styles.baseImage} draggable={false} />
              </div>

              {/* Vertical Divider Line */}
              <div
                className="slider-divider"
                style={{
                  ...styles.sliderDivider,
                  left: `${sliderPos}%`,
                }}
              >
                <div className="slider-handle" style={styles.sliderHandle}>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                    <polyline points="15 18 9 12 15 6" />
                  </svg>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                    <polyline points="9 18 15 12 9 6" />
                  </svg>
                </div>
              </div>

              {/* Labels */}
              <div style={styles.splitLabelBefore}>ORIGINAL</div>
              <div style={styles.splitLabelAfter}>ENHANCED</div>
            </div>
          )}

          {/* Mode 2: A/B Toggle */}
          {mode === "toggle" && (
            <div style={{
              ...styles.canvasTransform,
              transform: `translate(${position.x}px, ${position.y}px) scale(${scale})`,
            }}>
              <img
                src={toggleView === "before" ? before : after}
                alt={toggleView}
                style={styles.baseImage}
                draggable={false}
              />
              <div style={styles.toggleFloatingBar}>
                <button
                  style={pillBtn(toggleView === "before")}
                  onClick={(e) => { e.stopPropagation(); setToggleView("before"); }}
                >
                  Before
                </button>
                <button
                  style={pillBtn(toggleView === "after")}
                  onClick={(e) => { e.stopPropagation(); setToggleView("after"); }}
                >
                  After
                </button>
              </div>
            </div>
          )}

          {/* Mode 3: Side-by-Side */}
          {mode === "side" && (
            <div style={{
              ...styles.sideBySideContainer,
              transform: `translate(${position.x}px, ${position.y}px) scale(${scale})`,
            }}>
              <div style={styles.sideCol}>
                <div style={styles.sideBadge}>BEFORE</div>
                <img src={before} alt="Before" style={styles.sideImage} draggable={false} />
              </div>
              <div style={styles.sideCol}>
                <div style={styles.sideBadge}>AFTER</div>
                <img src={after} alt="After" style={styles.sideImage} draggable={false} />
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Bottom Download & Export Toolbar */}
      <div style={styles.downloadRow}>
        {allSteps && (
          <div style={{ position: "relative" }} ref={dropdownRef}>
            <button
              onClick={() => setIsDropdownOpen(!isDropdownOpen)}
              style={{
                ...styles.selectDropdown,
                background: isDark ? "rgba(255, 255, 255, 0.05)" : "rgba(0, 0, 0, 0.05)",
                color: theme.colors.text,
                border: `1px solid ${theme.colors.border}`,
              }}
            >
              <span>Export Stage: <strong>{downloadStep}</strong></span>
              <span style={{ fontSize: "10px", marginLeft: "6px" }}>▼</span>
            </button>

            {isDropdownOpen && (
              <div style={{
                ...styles.dropdownMenu,
                background: isDark ? "#16171e" : "#ffffff",
                border: `1px solid ${theme.colors.border}`,
                boxShadow: "0 10px 30px rgba(0,0,0,0.4)",
              }}>
                {Object.keys(allSteps).map((stepKey) => (
                  <div
                    key={stepKey}
                    onClick={() => {
                      setDownloadStep(stepKey);
                      setIsDropdownOpen(false);
                    }}
                    style={{
                      ...styles.dropdownItem,
                      color: downloadStep === stepKey ? "#38bdf8" : theme.colors.text,
                      background: downloadStep === stepKey ? "rgba(56, 189, 248, 0.1)" : "transparent",
                    }}
                  >
                    {stepKey}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <button
          onClick={handleDownload}
          style={styles.downloadBtn}
          className="hover-scale-subtle"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="7 10 12 15 17 10" />
            <line x1="12" y1="15" x2="12" y2="3" />
          </svg>
          <span>Download High-Res PNG</span>
        </button>
      </div>
    </div>
  );
}

const styles = {
  wrapper: {
    width: "100%",
    maxWidth: "960px",
    display: "flex",
    flexDirection: "column",
    gap: "16px",
    margin: "0 auto",
  },
  topControlBar: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    width: "100%",
    flexWrap: "wrap",
    gap: "10px",
  },
  pillGroup: {
    display: "flex",
    alignItems: "center",
    padding: "3px",
    borderRadius: "24px",
    backdropFilter: "blur(8px)",
  },
  metaGroup: {
    display: "flex",
    alignItems: "center",
    gap: "10px",
  },
  resBadge: {
    padding: "5px 12px",
    borderRadius: "14px",
    fontSize: "11px",
    fontWeight: "700",
    letterSpacing: "0.5px",
  },
  iconBtn: {
    background: "transparent",
    border: "none",
    color: "inherit",
    width: "24px",
    height: "24px",
    cursor: "pointer",
    borderRadius: "50%",
    fontSize: "14px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  closeBtn: {
    width: "30px",
    height: "30px",
    borderRadius: "50%",
    background: "rgba(239, 68, 68, 0.15)",
    border: "1px solid rgba(239, 68, 68, 0.3)",
    color: "#ef4444",
    fontSize: "13px",
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    transition: "all 0.2s",
  },
  card: {
    width: "100%",
    borderRadius: "20px",
    overflow: "hidden",
    backdropFilter: "blur(16px)",
    position: "relative",
  },
  imageContainer: {
    width: "100%",
    minHeight: "480px",
    maxHeight: "640px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
    position: "relative",
    userSelect: "none",
  },
  canvasTransform: {
    width: "100%",
    height: "100%",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    position: "relative",
    transition: "transform 0.1s ease-out",
  },
  baseImage: {
    maxWidth: "100%",
    maxHeight: "620px",
    objectFit: "contain",
    display: "block",
  },
  clippedOverlay: {
    position: "absolute",
    top: 0,
    left: 0,
    width: "100%",
    height: "100%",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    pointerEvents: "none",
  },
  sliderDivider: {
    position: "absolute",
    top: 0,
    bottom: 0,
    width: "2px",
    backgroundColor: "#ffffff",
    boxShadow: "0 0 12px rgba(255, 255, 255, 0.8)",
    cursor: "ew-resize",
    zIndex: 10,
  },
  sliderHandle: {
    position: "absolute",
    top: "50%",
    left: "50%",
    transform: "translate(-50%, -50%)",
    width: "36px",
    height: "36px",
    borderRadius: "50%",
    backgroundColor: "#ffffff",
    boxShadow: "0 4px 16px rgba(0, 0, 0, 0.4)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    color: "#0f172a",
    cursor: "ew-resize",
  },
  splitLabelBefore: {
    position: "absolute",
    bottom: "16px",
    left: "16px",
    padding: "4px 10px",
    borderRadius: "8px",
    background: "rgba(0, 0, 0, 0.6)",
    color: "#ffffff",
    fontSize: "11px",
    fontWeight: "700",
    letterSpacing: "1px",
    pointerEvents: "none",
    zIndex: 5,
  },
  splitLabelAfter: {
    position: "absolute",
    bottom: "16px",
    right: "16px",
    padding: "4px 10px",
    borderRadius: "8px",
    background: "rgba(56, 189, 248, 0.8)",
    color: "#ffffff",
    fontSize: "11px",
    fontWeight: "700",
    letterSpacing: "1px",
    pointerEvents: "none",
    zIndex: 5,
  },
  toggleFloatingBar: {
    position: "absolute",
    bottom: "20px",
    left: "50%",
    transform: "translateX(-50%)",
    display: "flex",
    gap: "4px",
    padding: "4px",
    borderRadius: "24px",
    background: "rgba(0, 0, 0, 0.6)",
    backdropFilter: "blur(12px)",
    zIndex: 10,
  },
  sideBySideContainer: {
    display: "flex",
    width: "100%",
    height: "100%",
    gap: "12px",
    padding: "16px",
  },
  sideCol: {
    flex: 1,
    position: "relative",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    borderRadius: "12px",
    overflow: "hidden",
    background: "rgba(0, 0, 0, 0.2)",
  },
  sideBadge: {
    position: "absolute",
    top: "12px",
    left: "12px",
    padding: "4px 8px",
    borderRadius: "6px",
    background: "rgba(0, 0, 0, 0.7)",
    color: "#ffffff",
    fontSize: "10px",
    fontWeight: "700",
    zIndex: 2,
  },
  sideImage: {
    maxWidth: "100%",
    maxHeight: "560px",
    objectFit: "contain",
  },
  downloadRow: {
    display: "flex",
    justifyContent: "flex-end",
    alignItems: "center",
    gap: "12px",
    width: "100%",
    flexWrap: "wrap",
  },
  selectDropdown: {
    padding: "10px 16px",
    borderRadius: "12px",
    fontSize: "13px",
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    transition: "all 0.2s",
  },
  dropdownMenu: {
    position: "absolute",
    bottom: "100%",
    left: 0,
    marginBottom: "8px",
    borderRadius: "12px",
    padding: "6px",
    minWidth: "180px",
    zIndex: 30,
  },
  dropdownItem: {
    padding: "8px 12px",
    borderRadius: "8px",
    fontSize: "12px",
    fontWeight: "600",
    cursor: "pointer",
    transition: "background 0.15s",
  },
  downloadBtn: {
    padding: "10px 22px",
    borderRadius: "12px",
    background: "linear-gradient(135deg, #38bdf8 0%, #6366f1 100%)",
    color: "#ffffff",
    border: "none",
    fontSize: "13px",
    fontWeight: "700",
    letterSpacing: "0.4px",
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    gap: "8px",
    boxShadow: "0 4px 18px rgba(56, 189, 248, 0.3)",
    transition: "transform 0.15s ease, box-shadow 0.15s ease",
  },
};

export default ImageSlider;
