import { API_ENDPOINTS } from "./apiConfig";

/**
 * Safely extract a user-readable error message from a failed HTTP response,
 * handling both FastAPI JSON responses and proxy HTML/text error pages.
 */
async function parseErrorResponse(res, fallbackMessage) {
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      const data = await res.json();
      return data.detail || data.message || fallbackMessage;
    } catch {
      return fallbackMessage;
    }
  }
  try {
    const text = await res.text();
    if (text && text.length < 200 && !text.trim().startsWith("<")) {
      return text.trim();
    }
  } catch {
    // ignore read failure
  }
  return `${fallbackMessage} (HTTP ${res.status})`;
}

/**
 * Query backend health & active engine mode.
 */
export async function fetchHealth(signal) {
  const res = await fetch(API_ENDPOINTS.HEALTH, { signal });
  if (!res.ok) {
    throw new Error(`Health check failed (HTTP ${res.status})`);
  }
  return res.json();
}

/**
 * Upload an image to POST /process_stream and consume line-buffered NDJSON events.
 * Properly preserves partial JSON lines split across network chunks.
 */
export async function streamEnhancement(file, { onStep, onStatus, signal } = {}) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(API_ENDPOINTS.PROCESS_STREAM, {
    method: "POST",
    body: formData,
    signal,
  });

  if (!res.ok) {
    throw new Error(await parseErrorResponse(res, "Failed to process image"));
  }

  if (!res.body) {
    throw new Error("Streaming response body is unavailable in this browser.");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  const handleLine = (rawLine) => {
    const line = rawLine.trim();
    if (!line) return;

    let data;
    try {
      data = JSON.parse(line);
    } catch {
      return;
    }

    if (data.error) {
      throw new Error(data.error);
    }
    if (data.step && data.url && onStep) {
      onStep(data.step, data.url);
    }
    if (data.status && onStatus) {
      onStatus(data.status, data);
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    // Retain trailing incomplete line in buffer until next chunk or EOF
    buffer = lines.pop() ?? "";

    for (const line of lines) {
      handleLine(line);
    }
  }

  // Flush remaining bytes / trailing line
  buffer += decoder.decode();
  if (buffer.trim()) {
    handleLine(buffer);
  }
}

/**
 * Embed a secret UTF-8 message into a cover image via POST /encode.
 */
export async function encodeStegImage(file, message) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("message", message);

  const res = await fetch(API_ENDPOINTS.ENCODE, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(await parseErrorResponse(res, "Encoding failed"));
  }

  return res.json();
}

/**
 * Extract a hidden UTF-8 message from a carrier image via POST /decode.
 */
export async function decodeStegImage(file) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(API_ENDPOINTS.DECODE, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(await parseErrorResponse(res, "Decoding failed"));
  }

  return res.json();
}

/**
 * Download an output image directly as a lossless Blob without canvas re-encoding.
 * Preserves bit-exact LSB steganography pixels.
 */
export async function downloadImageFile(url, filename) {
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Download failed (HTTP ${res.status})`);
  }
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  try {
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}
