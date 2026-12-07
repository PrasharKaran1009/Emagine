import { useState, useMemo, useEffect } from "react";
import UploadBox from "../components/UploadBox";
import ImageSlider from "../components/ImageSlider";
import Loader from "../components/Loader";
import ProcessingHistory from "../components/ProcessingHistory";
import { useTheme } from "../theme/themeContextValue";

const STEP_ORDER = ["1_denoise", "2_upscale", "3_clahe", "4_color", "5_sharpen", "6_final", "5_final"];

function Enhancement({ showPipeline }) {
  const [image, setImage] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [selectedStep, setSelectedStep] = useState(null);
  const { theme, isDark } = useTheme();

  useEffect(() => {
    return () => {
      if (image && image.startsWith("blob:")) {
        URL.revokeObjectURL(image);
      }
    };
  }, [image]);

  const activeStepKey = useMemo(() => {
    if (!result || !result.steps) return null;
    
    // Explicit step inspection
    if (selectedStep && result.steps[selectedStep]) {
      return selectedStep;
    }
    
    // Default to latest finished state
    for (let i = STEP_ORDER.length - 1; i >= 0; i--) {
      const key = STEP_ORDER[i];
      if (result.steps[key]) {
        return key;
      }
    }
    return null;
  }, [result, selectedStep]);

  const activeStepImage = activeStepKey ? result.steps[activeStepKey] : null;

  const displayBefore = useMemo(() => {
    if (!selectedStep) return image;
    if (selectedStep === "6_final" || selectedStep === "5_final") return image;

    const index = STEP_ORDER.indexOf(selectedStep);
    
    if (index > 0) {
      const previousKey = STEP_ORDER[index - 1];
      if (result && result.steps && result.steps[previousKey]) {
        return result.steps[previousKey];
      }
    }
    return image;
  }, [selectedStep, result, image]);

  const handleReset = () => {
    setImage(null);
    setResult(null);
    setError(null);
    setSelectedStep(null);
  };

  return (
    <div style={{ 
      display: "flex", 
      width: "100%", 
      height: "100%", 
      flexGrow: 1,
    }}>
      
      {/* --- CENTER CANVAS --- */}
      <div style={{
        ...styles.centerPanel,
        background: theme.colors.surface,
        backgroundImage: isDark 
          ? "conic-gradient(from 0deg, rgba(214,205,191,0.06), rgba(214,205,191,0.01), rgba(214,205,191,0.06))" 
          : "conic-gradient(from 0deg, rgba(0,179,107,0.08), rgba(0,179,107,0.01), rgba(0,179,107,0.08))",
        border: `1px solid ${theme.colors.borderSoft}`,
        boxShadow: `inset 0 0 40px ${isDark ? "rgba(214,205,191,0.05)" : "rgba(0,179,107,0.12)"}, ${theme.glow}`, // Adding the inspectionInsetGlow from the snippet to the surface
      }}>
        
        <div style={{
           width: "100%", 
           display: "flex",
           flexDirection: "column",
           alignItems: "center",
        }}>
          {!image && (
            <div style={styles.header}>
              <div style={styles.pillBadge}>
                <span>✨ Universal Super-Resolution & DIP Engine</span>
              </div>
              <h1 style={{...styles.title, color: theme.colors.text}}>
                Interactive Image Intelligence
              </h1>
              <p style={{...styles.subtitle, color: theme.colors.muted}}>
                Restore clarity, remove high-frequency noise, and synthesize photorealistic details across 6 progressive deep-learning stages.
              </p>
            </div>
          )}

          <div style={styles.interactiveArea}>
          {error && (
            <div style={{
              width: "100%",
              maxWidth: "760px",
              marginBottom: "20px",
              padding: "14px 18px",
              borderRadius: "12px",
              background: "rgba(239, 68, 68, 0.12)",
              border: "1px solid rgba(239, 68, 68, 0.35)",
              color: "#ef4444",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              fontSize: "14px",
              fontWeight: "500",
            }}>
              <span>{error}</span>
              <button
                type="button"
                onClick={handleReset}
                style={{
                  background: "transparent",
                  border: "none",
                  color: "inherit",
                  fontWeight: "700",
                  cursor: "pointer",
                  marginLeft: "12px",
                }}
              >
                Try Again
              </button>
            </div>
          )}

          {!image && (
            <UploadBox
              setImage={setImage}
              setProcessing={setProcessing}
              setResult={setResult}
              setError={setError}
            />
          )}

          {image && !activeStepImage && processing && (
            <div style={{
              ...styles.loadingContainer,
              background: theme.colors.surface,
              border: `1px dashed ${theme.colors.border}`
            }}>
              <Loader />
              <p style={{ marginTop: "16px", color: theme.colors.muted }}>Initializing stream...</p>
            </div>
          )}

          {image && activeStepImage && (
            <div className="card-animated window-glow" style={{ width: "100%", borderRadius: "16px" }}>
              <ImageSlider 
                before={displayBefore} 
                after={activeStepImage} 
                allSteps={result?.steps} 
                activeStepKey={activeStepKey} 
                onClose={handleReset}
                processing={processing}
              />
              
              {processing && (
                <div style={{
                  ...styles.processingPill,
                  background: `${theme.colors.primary}15`,
                  border: `1px solid ${theme.colors.primary}30`,
                  color: theme.colors.primary,
                }}>
                  <div className="pulse-dot"></div>
                  Generating next stage...
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>

      {/* --- RIGHT PANEL --- */}
      {showPipeline && (
        <aside style={{...styles.rightPanel, borderLeft: `1px solid ${theme.colors.borderSoft}`}}>
          <ProcessingHistory 
            result={result} 
            selectedStep={selectedStep} 
            onStepClick={setSelectedStep} 
          />
        </aside>
      )}

    </div>
  );
}

const styles = {
  centerPanel: {
    flexGrow: 1,
    margin: "16px",
    padding: "64px",
    overflowY: "auto",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    borderRadius: "24px",
  },
  header: {
    width: "100%",
    maxWidth: "960px",
    marginBottom: "40px",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    textAlign: "center",
  },
  pillBadge: {
    padding: "5px 14px",
    borderRadius: "20px",
    background: "rgba(56, 189, 248, 0.12)",
    border: "1px solid rgba(56, 189, 248, 0.3)",
    color: "#38bdf8",
    fontSize: "12px",
    fontWeight: "700",
    letterSpacing: "0.5px",
    marginBottom: "16px",
  },
  title: {
    fontSize: "36px",
    fontWeight: "800",
    marginBottom: "16px",
    letterSpacing: "-0.5px",
  },
  subtitle: {
    fontSize: "16px",
    maxWidth: "600px",
    margin: "0 auto",
    lineHeight: "1.6",
  },
  interactiveArea: {
    width: "100%",
    maxWidth: "1000px", // widened for premium stage feel
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
  },
  loadingContainer: {
    width: "100%",
    height: "400px",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    borderRadius: "24px",
  },
  processingPill: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: "10px",
    marginTop: "24px",
    padding: "10px 20px",
    borderRadius: "30px",
    fontSize: "14px",
    fontWeight: "500",
    width: "fit-content",
    margin: "24px auto 0",
  },
  rightPanel: {
    width: "350px",
    minWidth: "350px",
    height: "100%",
  },
};

export default Enhancement;