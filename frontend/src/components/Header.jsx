import React, { useState, useEffect } from "react";
import { useTheme } from "../theme/themeContextValue";
import API_BASE_URL from "../api/apiConfig";
import { fetchHealth } from "../api/emagineApi";

function Header() {
  const { theme, isDark } = useTheme();
  const [engineStatus, setEngineStatus] = useState("Engine Active");

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(controller.signal)
      .then((data) => {
        if (data.is_super_light || data.engine_mode === "super_light") {
          setEngineStatus("Super-Light Setup • Active");
        } else {
          setEngineStatus("Neural Engine v2.0 • Active");
        }
      })
      .catch((err) => {
        if (err.name !== "AbortError") {
          setEngineStatus("Super-Light Setup • Ready");
        }
      });
    return () => controller.abort();
  }, []);

  return (
    <header
      style={{
        ...styles.header,
        background: isDark ? "rgba(10, 10, 14, 0.75)" : "rgba(255, 255, 255, 0.8)",
        backdropFilter: "blur(16px)",
        WebkitBackdropFilter: "blur(16px)",
        borderBottom: `1px solid ${theme.colors.border}`,
      }}
    >
      <div style={styles.left}>
        <div style={styles.logoBadge}>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" style={{ color: "#38bdf8" }}>
            <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
          </svg>
        </div>
        <div style={styles.brandGroup}>
          <span style={{ ...styles.brand, color: theme.colors.text }}>EMAGINE</span>
          <span style={styles.tagline}>AI Restoration & Steganography</span>
        </div>
      </div>

      <div style={styles.right}>
        <div style={{
          ...styles.statusBadge,
          background: isDark ? "rgba(16, 185, 129, 0.12)" : "rgba(16, 185, 129, 0.15)",
          border: "1px solid rgba(16, 185, 129, 0.3)",
          color: isDark ? "#34d399" : "#059669",
        }}>
          <span style={styles.pulseDot} />
          <span>{engineStatus}</span>
        </div>

        <a
          href={`${API_BASE_URL}/docs`}
          target="_blank"
          rel="noreferrer"
          style={{
            ...styles.navLink,
            color: theme.colors.muted,
            border: `1px solid ${theme.colors.border}`,
          }}
          className="hover-scale-subtle"
        >
          API Docs
        </a>
      </div>
    </header>
  );
}

const styles = {
  header: {
    height: "72px",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "0 28px",
    position: "sticky",
    top: 0,
    zIndex: 50,
    transition: "background 0.3s ease",
  },
  left: {
    display: "flex",
    alignItems: "center",
    gap: "14px",
  },
  logoBadge: {
    width: "40px",
    height: "40px",
    borderRadius: "12px",
    background: "linear-gradient(135deg, rgba(56, 189, 248, 0.15) 0%, rgba(99, 102, 241, 0.15) 100%)",
    border: "1px solid rgba(56, 189, 248, 0.3)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    boxShadow: "0 0 16px rgba(56, 189, 248, 0.2)",
  },
  brandGroup: {
    display: "flex",
    flexDirection: "column",
  },
  brand: {
    fontSize: "19px",
    fontWeight: "900",
    letterSpacing: "1.5px",
    lineHeight: "1.1",
  },
  tagline: {
    fontSize: "11px",
    color: "#9ca3af",
    letterSpacing: "0.5px",
    fontWeight: "500",
    marginTop: "2px",
  },
  right: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
  },
  statusBadge: {
    display: "flex",
    alignItems: "center",
    gap: "8px",
    padding: "6px 14px",
    borderRadius: "20px",
    fontSize: "12px",
    fontWeight: "600",
    letterSpacing: "0.3px",
  },
  pulseDot: {
    width: "7px",
    height: "7px",
    borderRadius: "50%",
    backgroundColor: "#10b981",
    boxShadow: "0 0 8px #10b981",
  },
  navLink: {
    textDecoration: "none",
    padding: "6px 14px",
    borderRadius: "10px",
    fontSize: "12px",
    fontWeight: "600",
    transition: "all 0.2s ease",
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
};

export default Header;
