# Emagine — API Reference

**Base URL (Local Development):** `http://localhost:8000`  
**Interactive OpenAPI / Swagger UI:** `GET /docs`  
**OpenAPI JSON Schema:** `GET /openapi.json`  
**Authentication:** None (public stateless utility).

---

## Global Validation & Limits

- **Maximum Upload Size**: Controlled by `EMAGINE_MAX_UPLOAD_MB` (default: `15 MB`). Oversized requests return `413 Payload Too Large`.
- **Empty File Upload**: Returns `400 Bad Request`.
- **Ephemeral Artifact Retention**: Generated output files expire automatically via background TTL cleanup (`EMAGINE_OUTPUT_TTL_SECONDS`, default `3600` seconds).

---

## Endpoints

### 1. Health & Engine Status
- **Routes**: `GET /health`, `GET /api/health`
- **Response (`200 OK`)**:
```json
{
  "service": "Emagine API",
  "version": "2.0.0",
  "status": "healthy",
  "engine_mode": "super_light",
  "is_super_light": true,
  "description": "Super-Light Setup (Link-Ready DIP)",
  "timestamp": 1765110000.123
}
```

---

### 2. Synchronous 6-Stage Image Enhancement
- **Route**: `POST /process`
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `file` *(required)*: Image binary (PNG, JPEG, WebP, BMP, etc. supported by OpenCV `imdecode`).
- **Response (`200 OK`)**:
```json
{
  "final": "http://localhost:8000/output/a1b2c3d4e5f6/result.jpg",
  "steps": {
    "1_denoise": "http://localhost:8000/output/a1b2c3d4e5f6/1_denoise.jpg",
    "2_upscale": "http://localhost:8000/output/a1b2c3d4e5f6/2_upscale.jpg",
    "3_clahe": "http://localhost:8000/output/a1b2c3d4e5f6/3_clahe.jpg",
    "4_color": "http://localhost:8000/output/a1b2c3d4e5f6/4_color.jpg",
    "5_sharpen": "http://localhost:8000/output/a1b2c3d4e5f6/5_sharpen.jpg",
    "6_final": "http://localhost:8000/output/a1b2c3d4e5f6/6_final.jpg"
  }
}
```
- **Error Responses**:
  - `400 Bad Request`: `{"message": "Invalid image payload"}` or `{"detail": "Uploaded file is empty."}`
  - `413 Payload Too Large`: `{"detail": "Uploaded file exceeds maximum allowed size of 15 MB."}`
  - `500 Internal Server Error`: `{"message": "Internal server error while processing image."}`

---

### 3. Streaming 6-Stage Image Enhancement (NDJSON)
- **Route**: `POST /process_stream`
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `file` *(required)*: Image binary.
- **Response (`200 OK`, `application/x-ndjson`)**: Newline-delimited JSON events emitted progressively:
```json
{"status": "analyzing", "session_id": "a1b2c3d4e5f6"}
{"step": "1_denoise", "url": "http://localhost:8000/output/a1b2c3d4e5f6/1_denoise.jpg", "status": "processing"}
{"step": "2_upscale", "url": "http://localhost:8000/output/a1b2c3d4e5f6/2_upscale.jpg", "status": "processing"}
{"step": "3_clahe", "url": "http://localhost:8000/output/a1b2c3d4e5f6/3_clahe.jpg", "status": "processing"}
{"step": "4_color", "url": "http://localhost:8000/output/a1b2c3d4e5f6/4_color.jpg", "status": "processing"}
{"step": "5_sharpen", "url": "http://localhost:8000/output/a1b2c3d4e5f6/5_sharpen.jpg", "status": "processing"}
{"step": "6_final", "url": "http://localhost:8000/output/a1b2c3d4e5f6/6_final.jpg", "status": "processing"}
{"status": "done", "session_id": "a1b2c3d4e5f6"}
```
- **Mid-Stream Error Event**:
```json
{"error": "Failed to complete image enhancement stream."}
```

---

### 4. Steganography Encode
- **Route**: `POST /encode`
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `file` *(required)*: Cover image binary (converted to RGB; output is strictly lossless PNG).
  - `message` *(required)*: Non-empty UTF-8 secret text (maximum `65,535` bits / ~8,191 ASCII bytes, bounded by `(W × H × 3 - 9 - 16) + (W × H × 3 - 9)` bits).
- **Response (`200 OK`)**:
```json
{
  "image_url": "http://localhost:8000/output/encoded_9f0c085183f34fc78e0fcf85b72672e6.png",
  "message": "Encoded successfully"
}
```
- **Error Responses**:
  - `400 Bad Request`: Empty message, invalid image format, image too small, or message exceeds 2-layer capacity / 65,535-bit header limit.
  - `413 Payload Too Large`: Exceeds upload cap.

---

### 5. Steganography Decode
- **Route**: `POST /decode`
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `file` *(required)*: Lossless PNG carrier previously encoded by Emagine.
- **Response (`200 OK`)**:
```json
{
  "secret_message": "Your extracted secret payload"
}
```
- **Error Responses**:
  - `400 Bad Request`: `{"detail": "No valid Emagine steganographic data found"}`, corrupt header, or invalid image format.
  - `413 Payload Too Large`: Exceeds upload cap.

---

### 6. Retrieve Output Artifact
- **Route**: `GET /output/{filename:path}`
- **Description**: Streams a generated JPEG enhancement stage or lossless PNG stego carrier from `OUTPUT_DIR`. Protected against directory traversal via `os.path.commonpath`.
- **Responses**:
  - `200 OK`: Binary image (`image/jpeg` or `image/png`).
  - `403 Forbidden`: Path traversal attempt blocked.
  - `404 Not Found`: File does not exist or expired.
