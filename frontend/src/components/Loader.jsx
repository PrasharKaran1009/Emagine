import { useTheme } from "../theme/themeContextValue";

function Loader({ label = "Processing image..." }) {
  const { theme } = useTheme();

  return (
    <div
      style={{
        padding: "30px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: "12px",
      }}
    >
      <div
        style={{
          width: "40px",
          height: "40px",
          border: `4px solid ${theme.colors.border}`,
          borderTop: `4px solid ${theme.colors.primary}`,
          borderRadius: "50%",
          animation: "spin 1s linear infinite",
        }}
      />
      <p style={{ color: theme.colors.muted, fontSize: "14px" }}>
        {label}
      </p>
    </div>
  );
}

export default Loader;
