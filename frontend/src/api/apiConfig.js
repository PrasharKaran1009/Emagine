const API_BASE_URL = import.meta.env.VITE_API_URL || (
  typeof window !== "undefined" && (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
    ? "http://localhost:8000"
    : "https://emagine.onrender.com"
);

export const API_ENDPOINTS = {
  HEALTH: `${API_BASE_URL}/health`,
  PROCESS: `${API_BASE_URL}/process`,
  PROCESS_STREAM: `${API_BASE_URL}/process_stream`,
  ENCODE: `${API_BASE_URL}/encode`,
  DECODE: `${API_BASE_URL}/decode`,
  OUTPUT: (filename) => `${API_BASE_URL}/output/${filename}`,
};

export default API_BASE_URL;
