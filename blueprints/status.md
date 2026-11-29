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
- [x] **Task 1.6**: Verified automated test suite (10/10 passed in 3.11s) and Vite build (274ms).

---

## Recent Session Log
- **2026-11-29 (Session 3)**: Integrated deployable ONNX Real-ESRGAN Compact model (`realesr-general-x4v3.onnx`) running in 75ms on CPU. Configured unified single-service deployment where FastAPI serves the built React app at `/`. Completely revamped UI with interactive split-screen wipe comparison slider, multi-view modes (split/toggle/side-by-side), resolution badges, and upgraded Processing Timeline with micro-stats. Test suite runtime dropped from 108s to 3.11s with 100% pass rate.
- **2026-11-29 (Session 2)**: Resolved model failure by pinning `numpy<2` and installing `opencv-contrib-python-headless`. Added Windows Real-ESRGAN Vulkan binaries. Built bit-exact Python stego fallback (`steg_native.py`). Refactored `backend/app.py` for UUID session isolation.
- **2026-11-29 (Session 1)**: Initialized KNOT framework. Diagnosed fatal model mode failure. Restructured blueprints and created `blueprints/documentation/` suite.
