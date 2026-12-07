# Emagine — Architectural & Engineering Design Decisions

This document records the rationale behind major technical choices in Emagine so future maintainers understand *why* the codebase is structured as it is.

---

## DD-01: Default `super_light` Pure-DIP Mode vs. `better_alternative` Neural Archive
- **Context**: The backend is deployed on Render's free tier (`512 MB RAM`, shared CPU). Running Real-ESRGAN ONNX or NCNN Vulkan models caused memory exhaustion and 30-minute hangs at Stage 2.
- **Decision**: Default `EMAGINE_ENGINE_MODE` to `"super_light"`, executing pure OpenCV/NumPy DIP operations (bilateral denoise + Lanczos-4 sinc interpolation with Laplacian high-boost + HSV CLAHE + saturation/contrast + unsharp mask). Archive heavy neural models and optional C++17 tooling in `better_alternative/` behind an environment toggle (`EMAGINE_ENGINE_MODE=better_alternative`).
- **Trade-off**: `super_light` sacrifices learned neural texture hallucination in exchange for deterministic sub-second execution and `< 25 MB` incremental RAM overhead on free cloud tiers.

## DD-02: Dual-Layer LSB Steganography with Pure-Python Default & C++ Interoperability
- **Context**: Native C++ binaries require platform-specific compilation (`g++`) and subprocess disk marshaling, whereas pure Python/NumPy (`steg_native.py`) executes directly in memory on any OS.
- **Decision**: Implement bit-exact protocol parity between `backend/encoding/steg_native.py` and `backend/encoding/steganography.cpp` (16-bit big-endian bit-length header in channels `0..15`, Layer 0 payload from channel `16`, automatic Layer 1 spillover from channel `0`, trailing 9-byte `\x00\x00Emagine` signature stored in reverse). Use `steg_native.py` by default in `super_light` mode and retain C++ dispatch with automatic fallback in `better_alternative` mode.
- **Trade-off**: Slightly higher per-pixel CPU time on multi-megapixel images in Python compared to `-O3` C++, offset by zero subprocess spawn overhead and zero cross-platform binary breakage.

## DD-03: Lossless PNG for Steganography vs. JPEG for Enhancement Previews
- **Context**: Lossy JPEG DCT quantization destroys least-significant bits in steganographic carriers, whereas enhancement timeline thumbnails benefit from smaller HTTP payloads.
- **Decision**: Save `/encode` outputs strictly as lossless PNG (`out_img.save(out_path, format="PNG")`) and download them on the frontend via raw `fetch` → `Blob` (`downloadImageFile`) without HTML `<canvas>` re-encoding. Keep enhancement stage outputs (`1_denoise.jpg` .. `6_final.jpg`) as JPEG for fast progressive streaming.

## DD-04: Ephemeral UUID-Scoped Local Disk Storage with TTL Pruning
- **Context**: Emagine is a stateless image utility without user accounts or long-term persistence requirements. Early versions wiped a single shared `output/` folder on every request, breaking concurrent sessions.
- **Decision**: Isolate each enhancement run in `backend/output/{12-char-uuid}/` and each encoded carrier as `backend/output/encoded_{uuid}.png`. Anchor `OUTPUT_DIR` relative to `backend/` (independent of process CWD) and prune entries older than `EMAGINE_OUTPUT_TTL_SECONDS` (default 3600 s) in a FastAPI `BackgroundTasks` callback.
- **Trade-off**: Artifacts do not survive container restarts or multi-replica deployments. If horizontal scaling is later required, migrate output storage to S3/R2 with presigned URLs.

## DD-05: NDJSON Streaming for Progressive Pipeline Feedback
- **Context**: Users expect immediate visual feedback as each of the 6 enhancement stages completes rather than waiting for the entire pipeline.
- **Decision**: Use `StreamingResponse(..., media_type="application/x-ndjson")` on `POST /process_stream` and consume it in `frontend/src/api/emagineApi.js` with an explicit line buffer across `ReadableStream` chunks.
- **Rationale**: Simpler than WebSockets (works over standard HTTP/1.1 POST with `multipart/form-data` upload in one round trip and passes through Render/Vercel proxies cleanly).

## DD-06: Single-Source Pipeline Execution (`process_pipeline` → `process_pipeline_stream`)
- **Context**: `process_pipeline` and `process_pipeline_stream` previously duplicated all 6 stages and adaptive threshold formulas.
- **Decision**: Make `process_pipeline_stream` the single authoritative generator and implement `process_pipeline` as a thin wrapper iterating over it. Eliminates behavioral drift between sync and streaming endpoints.

## DD-07: Plain CSS + React Context Theming (No CSS Framework Bloat)
- **Context**: The frontend uses React 19 + Vite 8 with only `react`, `react-dom`, and `react-router-dom` as runtime dependencies.
- **Decision**: Keep this minimal dependency footprint rather than introducing Tailwind CSS or third-party UI libraries. Separate `ThemeContext.jsx` (component export only) from `themeContextValue.js` (theme objects & `useTheme` hook) to maintain full Vite React Fast Refresh and ESLint compliance.

## DD-08: Default `WEB_CONCURRENCY=1` in Gunicorn
- **Context**: Hardcoding `workers = 2` in `gunicorn.conf.py` doubled baseline Python + OpenCV memory (~150 MB per worker) on 512 MB free-tier hosts.
- **Decision**: Default Gunicorn to `workers = int(os.getenv("WEB_CONCURRENCY", "1"))`, relying on FastAPI async I/O + `asyncio.to_thread` for concurrency while allowing horizontal worker scaling via environment variable on larger machines.
