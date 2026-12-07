# Emagine — Initial Codebase Audit

**Audit Date:** 2026-12-07  
**Repository:** `Emagine` (Branch: `main`, Head Commit: `e5353cd`, Working Tree: clean)  
**Scope:** Full-repository static analysis, dependency audit, security review, architectural discovery, and test/lint inspection prior to refactoring.

---

## 1. Project Overview

**Emagine** is a full-stack web application providing two core image processing capabilities:
1. **Progressive 6-Stage Image Enhancement Pipeline**: Accepts an uploaded image and streams intermediate visual artifacts over NDJSON (`1_denoise` → `2_upscale` → `3_clahe` → `4_color` → `5_sharpen` → `6_final`), rendered in an interactive before/after comparison UI.
2. **Dual-Layer LSB Image Steganography**: Encodes UTF-8 secret text into uncompressed RGB image channels using a 16-bit big-endian length header, Layer 0 / Layer 1 automatic spillover, and a trailing 9-byte `\x00\x00Emagine` signature, with matching decoding and extraction UI animations.

The system defaults to a lightweight pure-DIP mathematical mode (`EMAGINE_ENGINE_MODE=super_light`) for constrained free-tier cloud hosting (Render 512 MB RAM), with an optional high-compute neural/native engine archive (`better_alternative/`).

---

## 2. Actual Technology Stack (Verified from Source & Config)

> **Note:** The existing root `README.md` inaccurately claims Tailwind CSS, Lucide Icons, Axios, Vite 6, and Docker support. None of those exist in the repository. Below is the **verified** stack.

| Layer | Technology | Evidence |
| :--- | :--- | :--- |
| **Backend Web Framework** | FastAPI (`0.128.0`), Uvicorn (`0.40.0`), Gunicorn | `backend/app.py`, `backend/requirements.txt`, `backend/gunicorn.conf.py` |
| **Image Processing** | OpenCV (`opencv-contrib-python-headless 4.11.0.86`), NumPy (`1.26.4`), Pillow (`10.0.0`) | `backend/enhancement/`, `backend/encoding/steg_native.py` |
| **Optional Neural Runtime** | ONNX Runtime (`1.32.0`), Real-ESRGAN NCNN Vulkan binaries | `backend/enhancement/modules/onnx_superres.py`, `better_alternative/` |
| **Optional Native Stego** | C++17 (`g++ -std=c++17 -O3`) | `backend/encoding/steganography.cpp`, `backend/encoding/Makefile` |
| **Frontend Framework** | React `19.2.4`, React DOM `19.2.4`, React Router DOM `7.13.2` | `frontend/package.json` |
| **Frontend Build / Lint** | Vite `8.0.1`, `@vitejs/plugin-react 6.0.1`, ESLint `9.39.4` | `frontend/package.json`, `frontend/eslint.config.js` |
| **Frontend Styling** | Plain CSS (`src/index.css`) + React inline `style` objects + `ThemeContext` | `frontend/src/index.css`, `frontend/src/theme/ThemeContext.jsx` |
| **Frontend HTTP** | Native Fetch API (`fetch`, `ReadableStream`, `TextDecoder`) | `frontend/src/components/UploadBox.jsx`, `Encode.jsx`, `Decode.jsx` |
| **Persistence / Database** | None (ephemeral local filesystem storage in `output/` with TTL pruning) | `backend/app.py` |
| **Testing** | Pytest `9.2.0` (`FastAPI TestClient`, unit tests) | `pytest.ini`, `backend/tests/` |
| **Deployment** | Render (`backend/Procfile`, `backend/build.sh`, `backend/runtime.txt`, `gunicorn.conf.py`) + Vercel SPA | `frontend/src/api/apiConfig.js`, `backend/Procfile` |

---

## 3. Runtime Versions Observed

- **Python**: `3.11.9` (matches `backend/runtime.txt`: `python-3.11.9`)
- **Node.js**: `v24.13.0`
- **npm**: `11.6.2`
- **No CI/CD workflows** (`.github/workflows/` does not exist) and **no Dockerfile** exist in the repository.

---

## 4. Repository Structure (Pre-Refactor)

```text
Emagine/
├── backend/
│   ├── app.py                     # Monolithic FastAPI server (routes, CORS, storage, SPA mount)
│   ├── build.sh                   # Cloud build script
│   ├── gunicorn.conf.py           # Gunicorn worker config
│   ├── Procfile                   # Render web process command
│   ├── requirements.txt           # Unpinned Python dependencies (except numpy<2.0.0)
│   ├── runtime.txt                # Python 3.11.9 pin
│   ├── test_fail.py / test_steg.py / *.png  # Legacy ad-hoc scripts & fixtures
│   ├── decoding/decode_bridge.py  # Stego decode dispatcher (Python / C++)
│   ├── encoding/                  # encode_bridge.py, steg_native.py, steganography.cpp, Makefile
│   ├── enhancement/
│   │   ├── main.py                # Legacy unused FastAPI app
│   │   ├── pipeline.py            # Sync and streaming 6-stage pipelines
│   │   ├── modules/               # smoothing, resize, conversion, color_enhance, sharpening, histogram, onnx_superres
│   │   ├── utils/                 # analyzer, config, io (empty), resource_decision
│   │   └── tools/                 # ~65 MB of ONNX, ESPCN, and Real-ESRGAN Vulkan binaries/models
│   └── tests/                     # test_api.py, test_pipeline.py, test_steganography.py
├── better_alternative/            # Full duplicate (~65 MB) of AI models, binaries, and C++ source
├── blueprints/                    # KNOT methodology docs (status, system_design, roadmap, scan_report)
├── docs/                          # architecture.svg, architecture.png, preview.png
├── frontend/
│   ├── src/
│   │   ├── api/apiConfig.js       # Base URL & endpoint map
│   │   ├── components/            # Header, Sidebar, UploadBox, ImageSlider, ProcessingHistory, Loader, PipelineSteps, EncodeAnimation, DecodeAnimation
│   │   ├── pages/                 # Enhancement, Encode, Decode
│   │   ├── styles/                # Unused legacy CSS files (App.css, index.css, global.css)
│   │   └── theme/                 # ThemeContext.jsx, theme.js
│   └── ...
├── knot/                          # KNOT methodology templates
└── output/                        # Runtime artifacts accidentally written to repo root during tests
```

---

## 5. Current Architecture

The repository implements a **Client-Server Modular Monolith**:
- **Frontend SPA (`frontend/`)**: React 19 client-side router with 3 routes (`/`, `/encode`, `/decode`). Communicates with the backend via HTTP `multipart/form-data` requests and consumes an NDJSON stream for progressive image enhancement.
- **Backend API (`backend/app.py`)**: Single-file FastAPI application that handles HTTP routing, file ingestion, session-isolated filesystem output (`output/{request_id}/`), background TTL pruning, and optional static SPA serving from `frontend/dist`.
- **Compute Modules**:
  - `backend/enhancement/`: Stateless DIP pipeline functions (analyze → denoise → upscale → CLAHE → color → sharpen).
  - `backend/encoding/` & `backend/decoding/`: Dual-layer LSB steganography implemented in Python/NumPy (`steg_native.py`) with an optional C++17 CLI engine (`steganography.cpp`).

---

## 6. Major Modules & Responsibilities

| Module | Responsibility |
| :--- | :--- |
| `backend/app.py` | ASGI entrypoint, CORS, endpoints (`/health`, `/process`, `/process_stream`, `/encode`, `/decode`, `/output/{filename}`, SPA fallback), TTL file cleanup. |
| `backend/enhancement/pipeline.py` | Orchestrates 6-stage enhancement synchronously (`process_pipeline`) and as a generator (`process_pipeline_stream`). |
| `backend/enhancement/utils/analyzer.py` | Computes grayscale mean brightness, Laplacian variance (sharpness), and 3x3 median-blur residual MSE (noise). |
| `backend/enhancement/modules/resize.py` | Input resolution capping (`cap_input_size`) and upscaling (`dip_mathematical_superres` in `super_light`, ONNX/Vulkan in `better_alternative`). |
| `backend/enhancement/modules/smoothing.py` | Bilateral filter (`super_light`) or Non-Local Means (`better_alternative`). |
| `backend/enhancement/modules/conversion.py` | HSV V-channel CLAHE contrast equalization. |
| `backend/enhancement/modules/color_enhance.py` | HSV saturation boost and linear brightness/contrast scaling (`convertScaleAbs`). |
| `backend/enhancement/modules/sharpening.py` | Gaussian unsharp masking (`addWeighted`). |
| `backend/encoding/steg_native.py` | Pure Python/NumPy dual-layer LSB encoder and decoder matching the C++ binary layout. |
| `frontend/src/pages/Enhancement.jsx` | Manages enhancement canvas state, step selection, before/after derivation, and timeline sidebar. |
| `frontend/src/components/UploadBox.jsx` | Dropzone UI, sample image generator, AND raw NDJSON fetch streaming logic (mixed concerns). |
| `frontend/src/components/ImageSlider.jsx` | Interactive split-wipe, A/B toggle, side-by-side viewer, wheel zoom/pan, and PNG export. |

---

## 7. Data Flow

1. **Enhancement Flow**: User drops file in `UploadBox` → `POST /process_stream` (`multipart/form-data`) → FastAPI decodes bytes via `cv2.imdecode` → `process_pipeline_stream` yields 6 NumPy BGR images → each step saved as JPEG to `output/{request_id}/{step}.jpg` → NDJSON line `{step, url, status}` streamed back → `UploadBox` updates `Enhancement` state → `ImageSlider` & `ProcessingHistory` render each step progressively.
2. **Encode Flow**: User selects image + text in `Encode.jsx` → `POST /encode` → FastAPI writes temporary file → `asyncio.to_thread(encode_message, ...)` → `steg_native.encode_steg` embeds header, payload bits (Layer 0 + Layer 1 spillover), and `\x00\x00Emagine` signature → saved as lossless PNG (`output/encoded_{uuid}.png`) → URL returned → rendered in `ImageSlider`.
3. **Decode Flow**: User uploads encoded PNG in `Decode.jsx` → `POST /decode` → FastAPI writes temporary file → `asyncio.to_thread(decode_message, ...)` → validates trailing `\x00\x00Emagine` watermark, reads 16-bit bit-length header, extracts UTF-8 payload → JSON `{secret_message}` returned → `DecodeAnimation` reveals text.

---

## 8. API & Storage Architecture

- **Database**: None.
- **File Storage**: Local ephemeral directory `OUTPUT_DIR = os.path.abspath("output")` (currently CWD-dependent). Background task `prune_expired_outputs(max_age_seconds=3600)` runs after each request.
- **Active Routes**:
  - `GET /health` and `GET /api/health` (duplicated!)
  - `POST /process`
  - `POST /process_stream`
  - `POST /encode`
  - `POST /decode`
  - `GET /output/{filename:path}`
  - `Mount /static_output` (redundant duplicate of `/output`)
  - `GET /` and `GET /{full_path:path}` (SPA static serving)

---

## 9. Existing Features vs. 10. Incomplete / Inaccurate Items

- **Working Features**: 6-stage DIP enhancement (sync & streaming), dual-layer LSB encode/decode (roundtrip & Layer 1 spillover), dark/light theme switching, split-wipe / A/B / side-by-side comparison viewer with zoom/pan, sample image generator, encode/decode animations.
- **Incomplete / Broken Details**:
  - `better_alternative/onnx_superres.py` points to a non-existent model path (`../tools/onnx_models/...` instead of `./onnx_models/...`) and `better_alternative` is not importable as a Python package from `backend/`.
  - `Enhancement.jsx` compares step `"6_final"` against `"5_sharpen"` (identical image!) instead of the original image because line 39 checks `"5_final"` instead of `"6_final"`.
  - `ImageSlider.jsx` re-encodes downloaded images through HTML `<canvas>`, which can corrupt steganographic LSB bits on color-managed browsers or fail when CORS headers are absent.

---

## 11–16. Classified Findings (Code Quality, Security, Performance, Testing, Docs, Technical Debt)

### Critical

| ID | Category | Affected File(s) | Evidence & Impact |
| :--- | :--- | :--- | :--- |
| **C-1** | Security (Path Traversal) | `backend/app.py:222,256` | `safe_path.startswith(OUTPUT_DIR)` and `file_path.startswith(FRONTEND_DIST)` lack a path-separator or `os.path.commonpath` check. A sibling directory sharing the same prefix (e.g. `output_private/...`) bypasses the guard. |
| **C-2** | Security / Reliability (Unbounded Upload / OOM) | `backend/app.py:79,117,165,199` | `await file.read()` buffers arbitrary upload sizes directly into RAM with no size cap. On a 512 MB Render container, a single large upload or decompression bomb causes an immediate OOM worker kill. |
| **C-3** | Data Integrity (Stego Download Corruption) | `frontend/src/components/ImageSlider.jsx:111-129` | `handleDownload` draws the image onto an HTML `<canvas>` and calls `canvas.toDataURL("image/png")`. Browser color-space conversion / premultiplied alpha can mutate LSB bit-planes in encoded steganography images, breaking subsequent decoding. |

### High

| ID | Category | Affected File(s) | Evidence & Impact |
| :--- | :--- | :--- | :--- |
| **H-1** | Correctness (NDJSON Chunk Splitting Bug) | `frontend/src/components/UploadBox.jsx:46-63` | Stream chunks are split directly via `chunk.split("\n")` without buffering incomplete trailing lines across `reader.read()` calls. Any NDJSON record split across TCP packets silently fails `JSON.parse` and drops that pipeline stage. |
| **H-2** | Correctness (Duplicate Route) | `backend/app.py:62-72,229-235` | `@app.get("/api/health")` is registered twice with conflicting response schemas; FastAPI silently shadows the second handler and emits duplicate OpenAPI behavior. |
| **H-3** | Security (CORS Wildcard + Credentials) | `backend/app.py:22-28` | `allow_origins=["*"]` combined with `allow_credentials=True` violates the Fetch/CORS specification and is overly permissive. |
| **H-4** | Security (Internal Exception Leakage) | `backend/app.py:110,148,183,211` | Catch-all `except Exception as e` returns raw `str(e)` to clients, leaking internal file paths or runtime error details. |
| **H-5** | Correctness (ESLint Failure — 7 Errors, 2 Warnings) | `EncodeAnimation.jsx`, `ImageSlider.jsx`, `Sidebar.jsx`, `Decode.jsx`, `Enhancement.jsx`, `ThemeContext.jsx` | `npm run lint` exits with code `1`. Includes duplicate object key `color` (`Sidebar.jsx:22`), impure `Math.random()` during render (`EncodeAnimation.jsx:9`), synchronous `setState` in `useEffect` (`ImageSlider.jsx:98`), and unused state (`Decode.jsx:10`). |
| **H-6** | Correctness (Broken `6_final` Before/After Comparison) | `frontend/src/pages/Enhancement.jsx:39` | `if (selectedStep === "5_final") return image;` checks legacy key `"5_final"`. Selecting `"6_final"` compares against `"5_sharpen"`, which is pixel-identical, making the split slider show zero difference. |
| **H-7** | Error Handling (Silent Upload Failures) | `frontend/src/components/UploadBox.jsx:66-69` | Network/HTTP/stream errors in `Enhancement` are only logged to `console.error`; the UI displays no error message and `data.error` NDJSON events are ignored. |
| **H-8** | Security / Correctness (Unsanitized Filename Extension) | `backend/app.py:162,196` | `ext = os.path.splitext(file.filename or "")[1]` uses client-supplied extension unvalidated when constructing `temp_in_{uuid}{ext}` on disk. |
| **H-9** | Documentation Accuracy (Fabricated Claims in README) | `README.md`, `docs/architecture.svg` | Root `README.md` documents non-existent API endpoints (`/api/enhance`, `/api/encode`, `/api/decode`, `/api/outputs/...`), non-existent stack items (Tailwind CSS, Lucide Icons, Axios, Vite 6, Docker), wrong noise formula (DoG instead of median-blur MSE), and wrong step filenames (`step_1.png` instead of `1_denoise.jpg`). |

### Medium

| ID | Category | Affected File(s) | Evidence & Impact |
| :--- | :--- | :--- | :--- |
| **M-1** | Correctness (CWD-Dependent `OUTPUT_DIR`) | `backend/app.py:30` | `os.path.abspath("output")` changes location depending on launch directory (`<repo>/output` during pytest vs `<repo>/backend/output` during `uvicorn` from `backend/`). |
| **M-2** | Architecture (Mixed UI & API Logic) | `frontend/src/components/UploadBox.jsx`, `Encode.jsx`, `Decode.jsx` | NDJSON streaming, `FormData` construction, and `fetch` error parsing are embedded directly inside UI components instead of an API service layer. |
| **M-3** | Performance / Memory (Object URL Leak) | `UploadBox.jsx:12`, `Enhancement.jsx`, `Encode.jsx`, `Decode.jsx` | `URL.createObjectURL(file)` is never revoked via `URL.revokeObjectURL` on reset or unmount. |
| **M-4** | Performance (Gunicorn 2 Workers on 512 MB RAM) | `backend/gunicorn.conf.py:8`, `backend/Procfile` | Hardcoded `workers = 2` doubles baseline Python + OpenCV memory usage on Render's 512 MB free tier. |
| **M-5** | Technical Debt (`better_alternative` Path & Package Bugs) | `better_alternative/onnx_superres.py:12`, `backend/enhancement/modules/resize.py:82` | `better_alternative/onnx_superres.py` looks in `../tools/onnx_models/` (wrong path) and `better_alternative` lacks package resolution when `backend/` is CWD. |
| **M-6** | Dead / Obsolete Code & Legacy Files | `backend/enhancement/main.py`, `backend/enhancement/modules/histogram.py`, `backend/enhancement/utils/io.py`, `backend/test_fail.py`, `backend/test_steg.py`, `backend/*.png`, `frontend/src/components/PipelineSteps.jsx`, `frontend/src/App.css`, `frontend/src/styles/*` | Confirmed unused legacy modules, empty files, ad-hoc test scripts, and Vite template leftovers clutter the repository. `backend/enhancement/main.py` also contains an unguarded path traversal endpoint. |
| **M-7** | Logging & Observability | `backend/` (multiple files) | Uses bare `print()` statements instead of Python's `logging` module with structured levels. |
| **M-8** | Configuration Management | Repo root | No root `.env.example` documenting backend `EMAGINE_*` environment variables; `frontend/.env.development` is committed. |
| **M-9** | Technical Debt (Duplicated ~65 MB Binary Assets) | `backend/enhancement/tools/` vs `better_alternative/` | ~65 MB of model weights and Vulkan executables are duplicated verbatim in both directories. *(Flagged for user approval before removing tracked binary assets.)* |

### Low

| ID | Category | Affected File(s) | Evidence & Impact |
| :--- | :--- | :--- | :--- |
| **L-1** | Polish | `frontend/index.html:7` | `<title>frontend</title>` displays generic Vite template title in browser tab. |
| **L-2** | Redundancy | `backend/app.py:34` | `/static_output` static mount duplicates `/output/{filename:path}` and is unused by the frontend. |
| **L-3** | Unused Import | `backend/app.py:15` | `decision_maker` imported in `backend/app.py` but never referenced (triggers console print on startup). |
| **L-4** | Error Parsing Resilience | `frontend/src/pages/Encode.jsx:46`, `Decode.jsx:44` | `await res.json()` crashes if server/proxy returns non-JSON (e.g., 502 Bad Gateway HTML). |
| **L-5** | Dead Assets | `frontend/src/assets/hero.png`, `react.svg`, `vite.svg` | Default Vite template assets never imported anywhere. |

### Informational

| ID | Category | Details |
| :--- | :--- | :--- |
| **I-1** | Testing Coverage | 13 backend pytest tests pass (`test_api.py`, `test_pipeline.py`, `test_steganography.py`). Gaps: no tests for path traversal rejection, oversized upload rejection, invalid image upload to `/process` or `/encode`, `/health` schema, or frontend unit tests. |
| **I-2** | No Authentication | Application is an anonymous stateless image utility by design; no user accounts or secrets exist in source code. |

---

## 17. Prioritised Improvement Plan

1. **P0 (Security & Correctness)**: Fix path traversal checks (`os.path.commonpath`), enforce upload size limits & extension sanitization, fix CORS configuration, remove duplicate `/api/health`, stop leaking raw exceptions, fix `ImageSlider` lossless download, fix NDJSON line buffering, fix `6_final` comparison bug.
2. **P1 (Code Quality, Lint & Separation)**: Extract `frontend/src/api/emagineApi.js`, resolve all 7 ESLint errors + 2 warnings, add error UI state in `Enhancement.jsx`, revoke object URLs, anchor `OUTPUT_DIR` to `backend/output`, adopt Python `logging`, fix `better_alternative/onnx_superres.py` path resolution, make Gunicorn workers configurable via `WEB_CONCURRENCY`.
3. **P2 (Cleanup & Config)**: Safely remove confirmed dead code (`backend/enhancement/main.py`, `histogram.py`, `utils/io.py`, legacy root test scripts/fixtures, unused `PipelineSteps.jsx`, unused duplicate CSS files, unused template assets), add root `.env.example`, fix `index.html` title. *(Retain `better_alternative/` and `backend/enhancement/tools/` binaries pending explicit user sign-off on deleting tracked model blobs.)*
4. **P3 (Documentation & Verification)**: Write accurate, code-verified `docs/ARCHITECTURE.md`, `docs/architecture.mmd`, `docs/architecture.svg`, `docs/DESIGN_DECISIONS.md`, `docs/DEVELOPMENT_LOG.md`, `docs/ROADMAP.md`, `docs/API.md`, rewrite root `README.md` truthfully, expand backend tests, verify `pytest`, `eslint`, and `vite build`, and produce `docs/FINAL_ENGINEERING_REPORT.md`.
