# Emagine — Final Engineering Report

**Report Date:** 2026-12-07  
**Branch:** `main` (Base Commit: `e5353cd`)  
**Scope:** Complete repository audit, architecture discovery, diagram generation, targeted refactoring, security/error hardening, documentation overhaul, and build/test verification.

---

## 1. Initial Project Condition

At the start of the review (commit `e5353cd`, clean working tree), Emagine was a working prototype with functional 6-stage DIP image enhancement and dual-layer LSB steganography, but exhibited significant engineering, security, code-quality, and documentation gaps:
- Frontend ESLint failed with **7 errors and 2 warnings** (duplicate object key, impure `Math.random()` during render, synchronous `setState` in `useEffect`, unused state, Fast Refresh violations).
- Multiple real runtime bugs existed: NDJSON stream chunk splitting dropped steps across packet boundaries; `Enhancement.jsx` compared `"6_final"` against identical `"5_sharpen"` instead of the original image; `ImageSlider.jsx` re-encoded downloaded stego PNGs through HTML `<canvas>` risking LSB bit corruption; object URLs leaked memory; upload errors in `Enhancement` were silently swallowed.
- Backend security and reliability weaknesses existed: prefix-based `startswith()` path traversal checks, unbounded upload memory reads (OOM risk on 512 MB Render free tier), wildcard CORS with `allow_credentials=True`, duplicate `/api/health` route, client-supplied temp file extensions, CWD-dependent `OUTPUT_DIR`, raw exception leakage in 500 responses, and 2 hardcoded Gunicorn workers on 512 MB RAM.
- Root `README.md` and `docs/architecture.svg` contained fabricated claims (Tailwind CSS, Lucide Icons, Axios, Vite 6, Docker, `/api/enhance`, `step_1.png`, wrong noise formula).
- Legacy unused files (`backend/enhancement/main.py`, `histogram.py`, `utils/io.py`, ad-hoc root test scripts/PNGs, `PipelineSteps.jsx`, unused duplicate CSS files, Vite template assets) cluttered the repository.

---

## 2. Original Architecture Discovered

Emagine is a **Client-Server Modular Monolith** with zero database and zero authentication:
- **Frontend (`frontend/`)**: React `19.2.4` + React Router `7.13.2` + Vite `8.0.1` + Plain CSS/inline styles + Native Fetch API.
- **Backend (`backend/`)**: FastAPI `0.128.0` + Gunicorn/Uvicorn + OpenCV (`opencv-contrib-python-headless 4.11.0.86`) + NumPy `1.26.4` + Pillow `10.0.0`, backed by ephemeral local filesystem directories (`backend/output/`).
- **Compute Modes**: Default `EMAGINE_ENGINE_MODE=super_light` (pure DIP math + pure-Python `steg_native.py`) and optional `better_alternative` (archived ONNX Real-ESRGAN, Vulkan NCNN binaries, ESPCN models, and C++17 steganography).

---

## 3. Improvements Implemented

- **Security Hardening**: `os.path.commonpath` directory traversal protection, bounded upload reader (`EMAGINE_MAX_UPLOAD_MB=15`, HTTP 413), sanitized temp file names (`.img`), compliant CORS configuration (`EMAGINE_CORS_ORIGINS`), sanitized HTTP 500 error responses.
- **Reliability & Performance**: Anchored `OUTPUT_DIR` relative to `backend/`, configurable `WEB_CONCURRENCY` (default `1` for 512 MB hosts), eliminated sync/stream pipeline duplication (`process_pipeline` delegates to `process_pipeline_stream`), fixed `better_alternative/onnx_superres.py` model path resolution, adopted Python's `logging` module.
- **Frontend Bug Fixes & Separation**: Extracted `frontend/src/api/emagineApi.js` with line-buffered NDJSON stream parsing, lossless Blob downloads (preserving stego LSB pixels), safe non-JSON error parsing, fixed `6_final` comparison vs original image, added user-facing error banner in `Enhancement.jsx`, revoked object URLs on cleanup, fixed browser `<title>`, and resolved all 9 ESLint problems.

---

## 4. Folder Structure Changes

No disruptive restructuring was imposed. Surgical, justified additions and consolidations were made:
- Added `frontend/src/api/emagineApi.js` (HTTP & streaming client separated from UI components).
- Added `frontend/src/theme/themeContextValue.js` (separated theme constants & `useTheme` hook from `ThemeContext.jsx` component).
- Added `.env.example` at repository root.
- Moved `backend/enhancement/utils/resource_decision.py` → `better_alternative/resource_decision.py`.
- Consolidated technical documentation inside `docs/`.

---

## 5. Duplicate / Dead Code Removed

- **Backend**: Removed `backend/enhancement/main.py` (obsolete unguarded FastAPI app), `backend/enhancement/modules/histogram.py`, `backend/enhancement/modules/onnx_superres.py` (duplicate), `backend/enhancement/tools/` (~65 MB duplicate model/binary assets now canonical in `better_alternative/`), `backend/enhancement/utils/io.py` (0 bytes), `backend/test_fail.py`, `backend/test_steg.py`, `backend/test_encoded.png`, `backend/test_fixture.png`, `backend/tiny.png`, duplicate `@app.get("/api/health")` handler, and redundant `/static_output` mount.
- **Dependencies**: Split `onnxruntime` and `opencv-contrib-python-headless` into `better_alternative/requirements.txt` and pinned bounded ranges in `backend/requirements.txt` (using lean `opencv-python-headless`) for faster, lighter Render free-tier builds.
- **Frontend**: Removed `frontend/src/components/PipelineSteps.jsx`, `frontend/src/App.css`, `frontend/src/styles/` (`App.css`, `index.css`, `global.css`), `frontend/src/theme/theme.js` (after migrating `Loader.jsx` to `useTheme()`), and unused Vite template assets (`hero.png`, `react.svg`, `vite.svg`).
- **Docs**: Removed stale inaccurate `docs/architecture.png`.

---

## 6. Error Handling Improvements

- Backend: Replaced bare `except:` and `print()` statements with structured `logging` (`emagine.*` loggers); kept explicit HTTP `400`/`403`/`404`/`413` responses while hiding internal tracebacks on `500` errors.
- Frontend: Added `parseErrorResponse` to handle both JSON API errors and HTML proxy errors (502/504); surfaced stream and network errors visibly in `Enhancement.jsx` with a retry button; propagated NDJSON `{"error": ...}` events.

---

## 7. Security Improvements

- Fixed path traversal guard (`_is_within_directory` using `os.path.realpath` + `os.path.commonpath`) on `/output/{filename:path}` and SPA fallback.
- Enforced bounded upload reads (`EMAGINE_MAX_UPLOAD_MB`, default 15 MB) and empty-file rejection across all 4 upload endpoints.
- Eliminated client-supplied filename extensions in temporary file creation.
- Fixed CORS `allow_credentials` when wildcard origin `*` is configured.
- Stopped leaking internal Python exception strings to clients on HTTP 500.

---

## 8. API & State Management Improvements

- Consolidated `/health` and `/api/health` into one consistent handler.
- Maintained 100% backward compatibility across `/process`, `/process_stream`, `/encode`, `/decode`, `/output/{filename}`, and `/health`.
- Eliminated cascading `setState` in `useEffect` (`ImageSlider.jsx`, `EncodeAnimation.jsx`), fixed `STEP_ORDER` memoization stability (`Enhancement.jsx`), removed unused `originalUrl` state (`Decode.jsx`), and added `AbortController` cleanup (`Header.jsx`) + `URL.revokeObjectURL` cleanup.

---

## 9. Architecture Diagram Generated

- Mermaid source: [`docs/architecture.mmd`](./architecture.mmd)
- Rendered vector SVG: [`docs/architecture.svg`](./architecture.svg)
- Embedded directly in root [`README.md`](../README.md) with an accurate explanation. Every component, route, module, and formula was verified against source code.

---

## 10. Documentation Created / Updated

- [`README.md`](../README.md) — Truthful, concise project overview, verified stack, setup, test, deploy, and limitations.
- [`docs/PROJECT_AUDIT.md`](./PROJECT_AUDIT.md) — Classified initial audit findings (Critical / High / Medium / Low / Informational).
- [`docs/ARCHITECTURE.md`](./ARCHITECTURE.md) — Verified system architecture, module responsibilities, data flows, and deployment topologies.
- [`docs/API.md`](./API.md) — Verified endpoint schemas, NDJSON format, validation limits, and error codes.
- [`docs/DESIGN_DECISIONS.md`](./DESIGN_DECISIONS.md) — Rationale for 8 core architectural decisions.
- [`docs/DEVELOPMENT_LOG.md`](./DEVELOPMENT_LOG.md) — Complete record of refactoring, fixes, and removals.
- [`docs/ROADMAP.md`](./ROADMAP.md) — Prioritized future tasks and scale triggers.
- [`docs/FINAL_ENGINEERING_REPORT.md`](./FINAL_ENGINEERING_REPORT.md) — This report.
- [`.env.example`](../.env.example) — Backend environment variable reference.

---

## 11. Files Significantly Modified

- **Backend**: `backend/app.py`, `backend/enhancement/utils/config.py`, `backend/enhancement/pipeline.py`, `backend/enhancement/modules/resize.py`, `backend/encoding/encode_bridge.py`, `backend/decoding/decode_bridge.py`, `backend/gunicorn.conf.py`, `backend/Procfile`, `backend/tests/test_api.py`, `backend/tests/test_pipeline.py`, `better_alternative/onnx_superres.py`.
- **Frontend**: `frontend/index.html`, `frontend/src/api/apiConfig.js`, `frontend/src/api/emagineApi.js`, `frontend/src/theme/ThemeContext.jsx`, `frontend/src/theme/themeContextValue.js`, `frontend/src/pages/Enhancement.jsx`, `frontend/src/pages/Encode.jsx`, `frontend/src/pages/Decode.jsx`, `frontend/src/components/UploadBox.jsx`, `frontend/src/components/ImageSlider.jsx`, `frontend/src/components/Header.jsx`, `frontend/src/components/Sidebar.jsx`, `frontend/src/components/Loader.jsx`, `frontend/src/components/EncodeAnimation.jsx`.

---

## 12. Tests Executed & Actual Results

| Check | Command | Result |
| :--- | :--- | :--- |
| **Backend Unit & API Tests** | `python -m pytest backend/tests -v` | **PASS — 17 passed in 6.98s** (includes new tests for `/health` schema, invalid image, empty upload, oversized upload `413`, and path traversal rejection) |
| **Frontend Static Lint** | `npm run lint --prefix frontend` | **PASS — 0 errors, 0 warnings** (exit code `0`) |
| **Frontend Production Build** | `npm run build --prefix frontend` | **PASS — Built in 3.07s** (`39 modules transformed`, `dist/index.html`, CSS & JS bundles emitted cleanly) |

---

## 13. Remaining Technical Debt & 14. Known Limitations

- **Large Optional Model Binaries in Git**: `better_alternative/` holds ~65 MB of optional neural weights/Vulkan binaries (single canonical copy; duplicates removed from `backend/enhancement/tools/`). Consider migrating to Git LFS or release downloads if repository clone size becomes a concern.
- **No Frontend Automated Test Suite**: Only ESLint and Vite build checks exist for `frontend/`; Vitest/RTL is not yet installed.
- **No CI/CD Pipeline**: `.github/workflows/` has not been configured yet.
- **No Rate Limiting / Auth / Persistent Object Storage**: Single-node stateless local-disk utility; artifacts expire after 1 hour or container restart.
- **Steganography Confidentiality**: LSB embedding hides data visually without cryptographic encryption and does not survive lossy JPEG re-compression.

---

## 15. Status Breakdown & Recommended Next Tasks

### Completed
- Full codebase scan, initial audit (`docs/PROJECT_AUDIT.md`), architecture discovery (`docs/ARCHITECTURE.md`), and Mermaid + SVG diagrams (`docs/architecture.mmd`, `docs/architecture.svg`).
- Backend security, validation, logging, config, Gunicorn memory tuning, and pipeline deduplication.
- Removed ~65 MB of duplicate binary model assets from `backend/enhancement/tools/` and split optional neural dependencies into `better_alternative/requirements.txt` with bounded ranges in `backend/requirements.txt`.
- Frontend API service extraction (`emagineApi.js`), NDJSON buffering fix, lossless stego download fix, `6_final` comparison fix, error UI, object URL cleanup, and 100% ESLint pass.
- Safe removal of confirmed dead code and complete, truthful technical documentation overhaul.
- Verification via `pytest` (17/17 pass), `eslint` (0 errors), and `vite build` (success).

### Not Completed
- Frontend unit tests (Vitest + Testing Library) — not added to avoid introducing unrequested devDependencies.
- GitHub Actions CI workflow & rate-limiting middleware.

### Requires External Configuration or Human Intervention
- **Git Commit & Push**: Changes are left uncommitted in the working tree for your review; push to `origin/main` when ready to trigger Vercel & Render redeploys.
- **Render Dashboard**: Confirm `EMAGINE_ENGINE_MODE=super_light` and `WEB_CONCURRENCY=1` (and optional `EMAGINE_CORS_ORIGINS=https://emagine-roan.vercel.app`) are configured in Render environment settings.
