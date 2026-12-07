# Emagine — Development & Refactoring Log

## 2026-12-07 — Comprehensive Audit, Security Hardening, Refactoring & Documentation Overhaul

### Security & Reliability Hardening (Backend)
- **Fixed path traversal vulnerability** (`backend/app.py`): Replaced prefix `startswith()` checks with `os.path.realpath` + `os.path.commonpath` validation (`_is_within_directory`) in `GET /output/{filename:path}` and SPA fallback `serve_spa`.
- **Added upload size & empty-file guards** (`backend/app.py`, `backend/enhancement/utils/config.py`): Added `_read_upload_bounded()` enforcing `EMAGINE_MAX_UPLOAD_MB` (default `15 MB`, returning HTTP `413`) and rejecting empty uploads (HTTP `400`).
- **Sanitized temporary filenames** (`backend/app.py`): Stopped incorporating untrusted client `file.filename` extensions into disk temp paths during `/encode` and `/decode`.
- **Fixed CORS configuration** (`backend/app.py`, `config.py`): Made origins configurable via `EMAGINE_CORS_ORIGINS` and disabled `allow_credentials` when wildcard `*` is active.
- **Removed duplicate `/api/health` route** (`backend/app.py`): Consolidated into a single unified `/health` + `/api/health` handler returning `service`, `version`, `status`, `engine_mode`, `is_super_light`, `description`, and `timestamp`.
- **Prevented raw exception leakage & added structured logging**: Replaced bare `print()` statements with Python's `logging` module (`EMAGINE_LOG_LEVEL`) and sanitized HTTP 500 error responses.
- **Anchored `OUTPUT_DIR`**: Made `OUTPUT_DIR` resolve relative to `backend/output` (or `EMAGINE_OUTPUT_DIR`) rather than process CWD.
- **Made Gunicorn worker count configurable** (`backend/gunicorn.conf.py`, `backend/Procfile`): Switched to `WEB_CONCURRENCY` (default `1`) to prevent OOM on 512 MB containers.
- **Eliminated pipeline duplication** (`backend/enhancement/pipeline.py`): Refactored `process_pipeline` to delegate to `process_pipeline_stream` with shared `_select_adaptive_parameters`.
- **Fixed `better_alternative` ONNX model path** (`better_alternative/onnx_superres.py`, `backend/enhancement/modules/resize.py`): Corrected `_MODEL_PATH` to resolve inside `better_alternative/onnx_models/` and loaded the module via `importlib.util`.

### Frontend Architecture, Bug Fixes & Lint Compliance
- **Extracted API service layer** (`frontend/src/api/emagineApi.js`): Separated `fetchHealth`, `streamEnhancement`, `encodeStegImage`, `decodeStegImage`, and `downloadImageFile` from presentation components.
- **Fixed NDJSON stream chunk-boundary parsing** (`emagineApi.js`): Added proper line buffering across `ReadableStream` chunks and propagated `data.error` events to the UI.
- **Fixed lossless steganography downloads** (`ImageSlider.jsx`, `emagineApi.js`): Replaced `<canvas>` re-encoding with direct Blob download so encoded PNG LSB bit-planes remain bit-exact.
- **Fixed `6_final` comparison bug** (`Enhancement.jsx`): Updated `displayBefore` check to compare `"6_final"` against the original uploaded image instead of identical `"5_sharpen"`.
- **Added UI error state & object URL cleanup** (`Enhancement.jsx`, `Encode.jsx`, `Decode.jsx`): Added dismissible error banner in `Enhancement` and `URL.revokeObjectURL` cleanup to prevent browser memory leaks.
- **Resolved all 7 ESLint errors and 2 warnings**:
  - Split `ThemeContext.jsx` and `themeContextValue.js` for React Fast Refresh compliance.
  - Removed duplicate `color` key in `Sidebar.jsx`.
  - Used lazy state initializer and modal subcomponent mount reset in `EncodeAnimation.jsx`.
  - Replaced `useEffect` `setDownloadStep` with derived state in `ImageSlider.jsx`.
  - Removed unused `originalUrl` state in `Decode.jsx`.
  - Moved `STEP_ORDER` to module scope in `Enhancement.jsx`.
  - Migrated `Loader.jsx` to `useTheme()`.
- **Updated browser tab title** (`frontend/index.html`): Changed `<title>frontend</title>` to `Emagine — Image Enhancement & Steganography`.

### Confirmed Dead Code Removed / Archived
- **Archived**: Moved `backend/enhancement/utils/resource_decision.py` → `better_alternative/resource_decision.py`.
- **Removed confirmed dead & duplicate backend files**: `backend/enhancement/main.py` (obsolete unguarded FastAPI app), `backend/enhancement/modules/histogram.py`, `backend/enhancement/modules/onnx_superres.py` (duplicate), `backend/enhancement/tools/` (~65 MB duplicate model weights & Vulkan binaries now canonical in `better_alternative/`), `backend/enhancement/utils/io.py` (0 bytes), `backend/test_fail.py`, `backend/test_steg.py`, `backend/test_encoded.png`, `backend/test_fixture.png`, `backend/tiny.png`.
- **Split Python requirements**: Removed `onnxruntime` from `backend/requirements.txt` (switched to lean `opencv-python-headless` with bounded version ranges) and created `better_alternative/requirements.txt` for optional neural mode.
- **Removed confirmed dead frontend files**: `frontend/src/components/PipelineSteps.jsx`, `frontend/src/App.css`, `frontend/src/styles/` (unused legacy CSS), `frontend/src/theme/theme.js`, and unused Vite template assets (`hero.png`, `react.svg`, `vite.svg`).

### Documentation & Configuration
- Added root `.env.example`.
- Authored verified `docs/PROJECT_AUDIT.md`, `docs/ARCHITECTURE.md`, `docs/architecture.mmd`, `docs/architecture.svg`, `docs/API.md`, `docs/DESIGN_DECISIONS.md`, `docs/DEVELOPMENT_LOG.md`, `docs/ROADMAP.md`, and `docs/FINAL_ENGINEERING_REPORT.md`.
- Rewrote root `README.md` to match the verified codebase accurately.

---

## Previous Milestones (from Git History)
- **`e5353cd`**: Implemented `super_light` DIP mode and created `better_alternative/` archive.
- **`65128af`**: Added cloud resource detection and mathematical DIP super-resolution fallback.
- **`f5cc5a4`**: Added session-isolated UUID output directories, background TTL pruning, ONNX Real-ESRGAN integration, and modernized `ImageSlider` / `ProcessingHistory` UI.
- **`71949a9`**: Added input capping (`MAX_INPUT_SIDE`), Gunicorn 120s timeout, and OpenCV ESPCN fallback.
- **`c6ffda1`**: Implemented dual-layer LSB steganography C++ engine and backend modular layout.
