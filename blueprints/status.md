# Project Status & Working Memory
**Updated**: 2026-11-29 | **Commit**: 71949a9
**Type**: Full-Stack DIP & Steganography Web App
**Stage**: Stage 1 — High-Fidelity Pipeline & Architecture Hardening
**Scale Target**: Single-node MVP (<100 req/min)

## Core Mission
Transform Emagine from a prototype with basic filters and failing models into a scalable, production-grade image restoration and C++ steganographic embedding platform.

## Key Constraints & Non-Goals
- **Constraint**: Pure lossless PNG storage to prevent bit degradation in stego payloads.
- **Constraint**: Cross-platform CPU/GPU inference without brittle OS-specific ELF binaries.
- **Constraint**: Bounded resource consumption on restricted cloud containers (e.g. 512MB RAM free tier).
- **Non-Goal**: Multi-tenant RBAC / video upscaling in Stage 1.

## Blueprint Index
- `status.md`: Active context and immediate checklist.
- `system_design.md`: Tier boundaries, data flow, and error budgets.
- `roadmap.md`: Stage 1 & 2 milestones with numerical triggers.
- `scan_report.md`: Current audit findings and automated check logs.
- `documentation/`: Detailed deep-dive specifications.
  - `architecture.md`: System design and concurrency bottlenecks.
  - `enhancement_pipeline.md`: DIP stages, root-cause model analysis, and tuning.
  - `super_resolution_research.md`: Next-gen neural upscaler evaluation (ONNX vs NCNN).
  - `steganography.md`: Dual-layer C++ engine specification.
  - `api_spec.md`: REST and NDJSON streaming endpoints.

---

## Active Tasks
- [x] **Task 1.1**: Fix broken Python dependencies (`numpy<2`, install `opencv-contrib-python-headless`) and repair broken `steg_bridge` test imports.
- [x] **Task 1.2**: Isolate backend file storage with request UUIDs; remove global `clear_output_directory()` race conditions.
- [x] **Task 1.3**: Universal ONNX Neural Super-Resolution: Integrated compact Real-ESRGAN running in ~75ms on CPU with seamless tile blending.
- [x] **Task 1.4**: Unified Single-Service Deployment: Configured FastAPI to serve React production `dist/` directly at `/`, enabling one-click deployment on a single URL.
- [x] **Task 1.5**: Complete UI Modernization: Built interactive split-wipe slider, A/B toggle, side-by-side mode, zoom controls, and polished glassmorphic processing timeline.
- [x] **Task 1.6**: Low-Resource Cloud Fallback Guard: Added `EMAGINE_LOW_RESOURCE_MODE` and a 10s timeout guard in `resize.py` so restricted cloud containers (512MB RAM) never hang or OOM on Step 2.
- [x] **Task 1.7**: Verified automated test suite (12/12 passed in 2.85s) and Vite build.
- [x] **Task 1.8**: High-Definition Architecture & Documentation Overhaul: Generated vector SVG (`docs/architecture.svg`) and high-resolution raster (`docs/architecture.png`) architecture diagrams matching reference standard; rewrote comprehensive developer-grade `README.md` with full technical depth, memory layouts, badges, and benchmarks.
- [x] **Task 1.9**: Smart Resource Decision Maker & Zero-Hang Cloud Fallback: Solved 30-minute freeze at Step 2 on Render free tier (512MB RAM) by introducing `ResourceDecisionMaker` (automatically detecting `RENDER=true`, cgroup memory ceilings, and low RAM) to route directly to pure mathematical DIP super-resolution (`dip_mathematical_superres` with Lanczos-4 sinc interpolation and Laplacian high-frequency edge restoration in < 20ms). Hardened steganography bridge with seamless Python fallback. All 13 unit tests passing.
- [x] **Task 1.10**: Super-Light Setup & Better Alternative Archive: Isolated and archived all heavy AI/neural models, Vulkan binaries, ONNX weights, and C++ compilers into `better_alternative/`. Built a pure, ultra-fast 6-stage mathematical DIP setup for default execution in deployed links (~30ms total execution time, < 25MB RAM). Added `EMAGINE_ENGINE_MODE` switch (`super_light` vs `better_alternative`) so user can switch seamlessly whenever a custom domain/VPS is purchased.
- [x] **Task 1.11**: Complete Codebase Audit, Refactoring, Security Hardening & Documentation Overhaul: Fixed path traversal checks (`commonpath`), bounded uploads (15 MB cap), sanitized temp filenames, CORS wildcard+credentials fix, removed duplicate `/api/health`, unified sync/stream pipeline, extracted `frontend/src/api/emagineApi.js` with line-buffered NDJSON & lossless Blob download, fixed `6_final` comparison bug, resolved all 9 ESLint errors/warnings, removed confirmed dead code, created verified `docs/` suite (`PROJECT_AUDIT.md`, `ARCHITECTURE.md`, `architecture.mmd`, `architecture.svg`, `API.md`, `DESIGN_DECISIONS.md`, `DEVELOPMENT_LOG.md`, `ROADMAP.md`, `FINAL_ENGINEERING_REPORT.md`), and verified 17/17 pytest tests + ESLint + Vite build.

---

## Recent Session Log
- **2026-12-07 (Session 8)**: Executed full senior-engineer codebase audit, architecture discovery, safe refactoring, security/error hardening, dead-code removal, deduplication of ~65 MB duplicate model assets (`backend/enhancement/tools/` removed; `better_alternative/` is canonical), lean `backend/requirements.txt` + `better_alternative/requirements.txt` split, and complete verified documentation overhaul. Verified 17/17 pytest tests passing in 4.18s, 0 ESLint errors/warnings, and clean Vite production build.
- **2026-11-29 (Session 7)**: Created `better_alternative/` folder archiving Real-ESRGAN Compact ONNX, Vulkan NCNN binaries, and C++ steganography build tools. Configured default `super_light` engine mode running pure, instant DIP mathematical algorithms across all 6 steps (< 30ms total execution time, zero external binary or neural memory overhead, 100% cloud link uptime). Updated `config.py`, `resize.py`, `smoothing.py`, `encode_bridge.py`, and frontend components. All 13 unit tests verified passing.
- **2026-11-29 (Session 6)**: Resolved the 30-minute hang at Step 2 (Super-Resolution) on Render free tier. Built `ResourceDecisionMaker` (`backend/enhancement/utils/resource_decision.py`) which automatically detects cloud container environments (`RENDER`, `VERCEL`, cgroup limits) and memory constraints. Added `dip_mathematical_superres` in `resize.py` executing in under 20ms using pure DIP mathematical algorithms (Lanczos-4 anti-aliasing + Laplacian edge boost). Removed blocking context manager in `resize.py` that hung during thread pool exit. Hardened `encode_bridge.py` and `decode_bridge.py` so any binary failure falls back silently and seamlessly to bit-exact Python steganography. Updated frontend Header and ProcessingHistory. All 13 automated tests passed.
- **2026-11-29 (Session 5)**: Authored modern vector SVG (`docs/architecture.svg`) and high-res raster PNG (`docs/architecture.png`) architecture diagrams detailing the 8-layer dual-engine pipeline. Built comprehensive, publication-grade `README.md` complete with live preview embeds, statistical formulas, bit-plane memory layout diagrams, API specs, benchmarks, and deployment instructions. All 12 automated unit tests verified passing.
- **2026-11-29 (Session 4)**: Implemented low-resource cloud fallback guard (`EMAGINE_LOW_RESOURCE_MODE`) and execution timeout guard (10s) in `backend/enhancement/modules/resize.py`. Fixed API docs navigation link in `Header.jsx`. Added automated fallback unit tests. All 12 tests passed in 2.85s.
- **2026-11-29 (Session 3)**: Integrated deployable ONNX Real-ESRGAN Compact model (`realesr-general-x4v3.onnx`) running in 75ms on CPU. Configured unified single-service deployment where FastAPI serves the built React app at `/`. Completely revamped UI with interactive split-screen wipe comparison slider.
- **2026-11-29 (Session 2)**: Resolved model failure by pinning `numpy<2` and installing `opencv-contrib-python-headless`. Added Windows Real-ESRGAN Vulkan binaries. Built bit-exact Python stego fallback (`steg_native.py`).
- **2026-11-29 (Session 1)**: Initialized KNOT framework. Diagnosed fatal model mode failure. Restructured blueprints and created `blueprints/documentation/` suite.
