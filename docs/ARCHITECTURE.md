# Emagine — System Architecture

This document describes the **verified runtime architecture** of Emagine as discovered directly from the repository source code and configuration.

---

## 1. Architectural Pattern

Emagine is a **Client-Server Modular Monolith** with two independent processing domains exposed over a single FastAPI HTTP service:

1. **Frontend SPA (`frontend/`)**: React 19 single-page application built with Vite 8 and React Router 7. Can be deployed standalone (e.g., Vercel pointing to a remote Render backend) or served directly from `frontend/dist` by FastAPI in a single-service deployment.
2. **Backend API (`backend/`)**: FastAPI ASGI application running on Uvicorn / Gunicorn, exposing stateless REST + NDJSON streaming endpoints for image enhancement and steganography, backed by ephemeral UUID-scoped local disk storage.

There is **no database**, **no authentication layer**, and **no external message queue**. All computation executes in-process (offloaded to worker threads via `asyncio.to_thread`) or via optional local CLI binaries in `better_alternative` mode.

---

## 2. System Architecture Diagram

See the rendered vector diagram at [`docs/architecture.svg`](./architecture.svg) and its Mermaid source at [`docs/architecture.mmd`](./architecture.mmd).

---

## 3. Application Startup & Request Lifecycle

### Backend Startup (`backend/app.py`)
1. Loads configuration from `backend/enhancement/utils/config.py` (reading `EMAGINE_*` environment variables with safe defaults; `EMAGINE_ENGINE_MODE` defaults to `"super_light"`).
2. Initializes the FastAPI app (`title="Emagine API"`, `version="2.0.0"`), registers CORS middleware, ensures `OUTPUT_DIR` exists, and mounts `frontend/dist/assets` at `/assets` when a production frontend build is present.
3. Under Gunicorn (`backend/gunicorn.conf.py`), starts `UvicornWorker` processes with `timeout = 120s` and `graceful_timeout = 30s`.

### Frontend Startup (`frontend/src/main.jsx` → `App.jsx`)
1. Mounts React `StrictMode` wrapped in `ThemeProvider` (default dark theme, toggleable to light theme).
2. `BrowserRouter` registers three routes:
   - `/` → `Enhancement` (interactive 6-stage progressive image enhancement)
   - `/encode` → `Encode` (LSB steganography payload embedding)
   - `/decode` → `Decode` (LSB steganography payload extraction)
3. `Header` queries `GET /health` to display the active backend engine mode (`Super-Light Setup • Active` vs `Neural Engine v2.0 • Active`) and links to `${API_BASE_URL}/docs` for Swagger UI.

---

## 4. Major Modules & Responsibilities

### 4.1 Frontend (`frontend/src/`)
| Module | Responsibility |
| :--- | :--- |
| `api/apiConfig.js` | Resolves `API_BASE_URL` (`VITE_API_URL`, localhost detection, or production Render URL) and defines endpoint paths (`/health`, `/process`, `/process_stream`, `/encode`, `/decode`, `/output/:file`). |
| `api/emagineApi.js` *(introduced in refactor)* | Centralizes HTTP communication: `fetchHealth`, `streamEnhancement` (line-buffered NDJSON reader), `encodeImage`, `decodeImage`, and `downloadImageBlob`. |
| `pages/Enhancement.jsx` | Owns uploaded preview URL, streaming progress state, step selection, error banner, and before/after stage mapping. |
| `pages/Encode.jsx` | Coordinates cover image selection, secret message input, encode request, `EncodeAnimation` modal, and `ImageSlider` verification view. |
| `pages/Decode.jsx` | Coordinates carrier upload, decode request, `DecodeAnimation` reveal sequence, and extracted text display. |
| `components/UploadBox.jsx` | Drag-and-drop / file-picker dropzone plus in-browser canvas sample image generator. |
| `components/ImageSlider.jsx` | Split-wipe slider, A/B toggle, side-by-side view, wheel zoom/pan (1x–6x), natural resolution badge, and stage export download. |
| `components/ProcessingHistory.jsx` | Right-side 6-stage progress bar and clickable thumbnail timeline. |
| `components/EncodeAnimation.jsx` & `DecodeAnimation.jsx` | Visual overlays animating binary bit-encoding and watermark scanning/extraction. |
| `theme/ThemeContext.jsx` & `theme/themes.js` | Global light/dark palette state via React Context. |

### 4.2 Backend (`backend/`)
| Module | Responsibility |
| :--- | :--- |
| `app.py` | HTTP routes, upload validation & size guards, session-scoped output directories (`output/{request_id}/`), background TTL eviction (`prune_expired_outputs`), path-safe file serving, and SPA fallback. |
| `enhancement/utils/config.py` | Centralized environment-driven configuration (`ENGINE_MODE`, `MAX_INPUT_SIDE`, `UPSCALE_FACTOR`, `MAX_UPLOAD_MB`, `CORS_ORIGINS`, etc.). |
| `enhancement/utils/analyzer.py` | Computes grayscale mean brightness (`np.mean`), sharpness (`np.var(cv2.Laplacian)`), and noise (MSE residual of `cv2.medianBlur(gray, 3)`). |
| `enhancement/pipeline.py` | Executes the 6-stage DIP pipeline synchronously (`process_pipeline`) or progressively as a generator (`process_pipeline_stream`). |
| `enhancement/modules/smoothing.py` | Stage 1: Edge-preserving bilateral filter (`super_light`) or `fastNlMeansDenoisingColored` (`better_alternative`). |
| `enhancement/modules/resize.py` | Input resolution cap (`cap_input_size`) + Stage 2: Lanczos-4 + Laplacian high-boost (`dip_mathematical_superres` in `super_light`) or ONNX/Vulkan super-resolution (`better_alternative`). |
| `enhancement/modules/conversion.py` | Stage 3: Adaptive CLAHE on the HSV Value (`V`) channel. |
| `enhancement/modules/color_enhance.py` | Stage 4: HSV saturation scaling + linear brightness/contrast adjustment (`cv2.convertScaleAbs`). |
| `enhancement/modules/sharpening.py` | Stage 5: Gaussian unsharp masking (`cv2.addWeighted`). |
| `encoding/steg_native.py` | Pure Python/NumPy dual-layer LSB encoder and decoder implementing the exact Emagine bit-plane protocol. |
| `encoding/encode_bridge.py` & `decoding/decode_bridge.py` | Dispatches steganography to `steg_native.py` (`super_light`) or optional compiled C++17 binary `steg` (`better_alternative`) with automatic fallback. |

---

## 5. Data Flows

### 5.1 Progressive Image Enhancement (`POST /process_stream`)
```text
Browser (UploadBox / Enhancement)
  ── POST /process_stream (multipart/form-data: file) ──► FastAPI
     1. Validate payload size <= MAX_UPLOAD_BYTES & decode via cv2.imdecode
     2. Create isolated session directory: output/{12-char-uuid}/
     3. Schedule background prune_expired_outputs(max_age=3600s)
     4. Stream NDJSON lines as process_pipeline_stream(image) yields:
        - {"status": "analyzing", "session_id": "..."}
        - Stage 1: 1_denoise  -> save 1_denoise.jpg -> yield {"step", "url", "status"}
        - Stage 2: 2_upscale  -> save 2_upscale.jpg -> yield ...
        - Stage 3: 3_clahe    -> save 3_clahe.jpg   -> yield ...
        - Stage 4: 4_color    -> save 4_color.jpg   -> yield ...
        - Stage 5: 5_sharpen  -> save 5_sharpen.jpg -> yield ...
        - Stage 6: 6_final    -> save 6_final.jpg   -> yield ...
        - {"status": "done", "session_id": "..."}
  ◄── Browser parses buffered NDJSON lines & loads images via GET /output/{id}/{step}.jpg
```

### 5.2 Steganography Encode & Decode (`POST /encode`, `POST /decode`)
```text
Encode:
  Browser (Encode.jsx) ── POST /encode (file + message) ──► FastAPI
    1. Validate upload size & open RGB image via Pillow
    2. Offload encode_message() via asyncio.to_thread
    3. Write trailing 9-byte watermark ("\x00\x00Emagine" in reverse at final 9 channels)
    4. Write 16-bit big-endian bit-length header in Layer 0 of channels 0..15
    5. Write UTF-8 message bits in Layer 0 (channels 16..safe-1), spilling to Layer 1 (channels 0..safe-1)
    6. Save strictly lossless PNG -> output/encoded_{uuid}.png
  ◄── Returns {"image_url": ".../output/encoded_{uuid}.png", "message": "Encoded successfully"}

Decode:
  Browser (Decode.jsx) ── POST /decode (file) ──► FastAPI
    1. Validate upload size & offload decode_message() via asyncio.to_thread
    2. Verify trailing "Emagine" signature at final 9 channels
    3. Read 16-bit bit-length header & extract bits across Layer 0 (+ Layer 1 spillover)
  ◄── Returns {"secret_message": "..."}
```

---

## 6. Deployment Topologies

1. **Split Cloud Deployment (Current Live Setup)**:
   - **Frontend**: Deployed as static Vite bundle on Vercel (`emagine-roan.vercel.app`), calling `https://emagine.onrender.com` (or `VITE_API_URL`).
   - **Backend**: Deployed on Render Free Tier (`512 MB RAM`) via `backend/Procfile` / `backend/gunicorn.conf.py` running in `EMAGINE_ENGINE_MODE=super_light`.
2. **Single-Service Deployment**:
   - `backend/build.sh` builds `frontend/dist`, and FastAPI serves both API routes and the React SPA from a single origin/port.
3. **High-Spec / VPS Deployment (`better_alternative`)**:
   - Setting `EMAGINE_ENGINE_MODE=better_alternative` enables optional ONNX Real-ESRGAN (`realesr-general-x4v3.onnx`), Vulkan NCNN binaries, Non-Local Means denoising, and compiled C++17 steganography (`steg`).
